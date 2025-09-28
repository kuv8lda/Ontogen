"""Sentiment analyzer module.

Инкапсулирует текущую гибридную стратегию sentiment:
1. Быстрая rule-based эвристика (fallback и baseline) – детерминированна и всегда доступна.
2. Опциональный HF transformers pipeline (включается флагом ONT_USE_HF_SENTIMENT),
   с поддержкой:
   - ленивой и/или фоновой (preload) инициализации
   - LRU кэширования результатов (SENTIMENT_CACHE_SIZE)
   - таймаута инференса (SENTIMENT_TIMEOUT_SEC) через отдельный поток
   - агрегированных счётчиков пропусков/ошибок (not_ready / timeout / infer_error)
   - периодического логирования агрегатов (metrics.sentiment_skips)

Цель вынесения: упростить `OntogenSystem._update_internal_state` и подготовить
будущий SentimentPort (hexagonal). Интерфейс пока минималистичен.

Contract:
  analyze(text: str) -> float
    Возвращает значение в диапазоне приблизительно [-1,1].
    При ошибках/таймаутах/недоступности модели — rule-based fallback.

  get_skip_stats() -> dict[str,int]
    Текущие накопленные счётчики пропусков HF path.

Безопасность и устойчивость:
  - Все исключения перехватываются локально; наружу не выбрасываются.
  - Логирование делегировано через logging_bootstrap (structured если доступно).

Допущения:
  - Rule-based логика перенесена без изменений (можно расширить позднее).
  - Текст для анализа обрезается до 512 символов для стабильного времени.
"""

from __future__ import annotations

from typing import Optional, Dict, Any
import threading

try:  # локальный логгер (structured wrapper если доступен)
    from .logging_bootstrap import get_logger as _get_logger
    _log = _get_logger()
except Exception:  # pragma: no cover - fallback
    import logging
    _log = logging.getLogger(__name__)

try:
    import os
    from config import (
        USE_HF_SENTIMENT,
        SENTIMENT_MODEL,
        SENTIMENT_TIMEOUT_SEC,
        SENTIMENT_CACHE_SIZE,
        SENTIMENT_LOG_SKIPS,
        SENTIMENT_SKIP_LOG_EVERY,
    )
except Exception:  # pragma: no cover
    # Если импорт конфигурации упал — используем безопасные дефолты
    USE_HF_SENTIMENT = False  # type: ignore
    SENTIMENT_MODEL = 'distilbert-base-uncased-finetuned-sst-2-english'  # type: ignore
    SENTIMENT_TIMEOUT_SEC = 6.0  # type: ignore
    SENTIMENT_CACHE_SIZE = 0  # type: ignore
    SENTIMENT_LOG_SKIPS = True  # type: ignore
    SENTIMENT_SKIP_LOG_EVERY = 50  # type: ignore


class SentimentAnalyzer:
    """Комбинированный sentiment анализатор.

    Не потокобезопасен для конкурентных вызовов HF инференса (см. Task 15 rate limiting),
    но потоково-безопасен относительно внутренних счётчиков (используется lock).
    """

    def __init__(self, enable_hf: Optional[bool] = None):
        self._enable_hf = bool(USE_HF_SENTIMENT if enable_hf is None else enable_hf)
        self._hf_pipeline = None  # лениво создаётся
        self._sentiment_ready = True  # если preload выключен — считаем готовым для ленивой инициализации
        self._skip_counts: Dict[str, int] = {
            'not_ready': 0,
            'timeout': 0,
            'infer_error': 0,
        }
        self._cache = None
        self._lock = threading.Lock()
        if SENTIMENT_CACHE_SIZE > 0:
            try:
                from collections import OrderedDict
                self._cache = OrderedDict()
            except Exception:
                self._cache = None

    # ----------------- публичный API -----------------
    def analyze(self, text: str) -> float:
        """Возвращает sentiment [-1,1] (heuristic bound).

        Алгоритм:
          1. Обрезка текста до 512 символов.
          2. Попытка HF path (если включён флаг и текст не пустой).
          3. Таймаут через join на thread.
          4. При неуспехе — rule-based fallback.
        """
        txt = (text or '')[:512]
        if not txt:
            return 0.0

        if self._enable_hf:
            val = self._try_hf(txt)
            if val is not None:
                # metrics.sentiment (source=hf, latency уже зафиксирована внутри _try_hf через отдельные latency метрики; здесь пишем единичное событие)
                try:
                    from .logging_bootstrap import get_logger as _glog
                    _glog().log_metric_row({  # type: ignore[attr-defined]
                        'event': 'metrics.sentiment',
                        'value': float(max(-1.0, min(1.0, val))),
                        'source': 'hf'
                    })
                except Exception:
                    pass
                return val
        # fallback rule-based
        rb = self._rule_based(txt)
        try:
            from .logging_bootstrap import get_logger as _glog
            _glog().log_metric_row({  # type: ignore[attr-defined]
                'event': 'metrics.sentiment',
                'value': float(max(-1.0, min(1.0, rb))),
                'source': 'rule'
            })
        except Exception:
            pass
        return rb

    def get_skip_stats(self) -> Dict[str, int]:
        with self._lock:
            return dict(self._skip_counts)

    def maybe_log_skips(self):
        if not SENTIMENT_LOG_SKIPS or SENTIMENT_SKIP_LOG_EVERY <= 0:
            return
        try:
            with self._lock:
                total = sum(int(v) for v in self._skip_counts.values())
                if total > 0 and (total % SENTIMENT_SKIP_LOG_EVERY == 0):
                    _log.log_metric_row({  # type: ignore[attr-defined]
                        'event': 'metrics.sentiment_skips',
                        'counts': dict(self._skip_counts),
                        'total': total,
                    })
        except Exception:
            pass

    # ----------------- HF path -----------------
    def _try_hf(self, txt: str) -> Optional[float]:
        # readiness check
        if self._sentiment_ready is False:
            with self._lock:
                self._skip_counts['not_ready'] += 1
            return None
        # lazy init
        if self._hf_pipeline is None:
            try:
                from transformers import pipeline
                self._hf_pipeline = pipeline('sentiment-analysis', model=SENTIMENT_MODEL)
                self._sentiment_ready = True
            except Exception as e:  # noqa: BLE001
                with self._lock:
                    self._skip_counts['infer_error'] += 1
                _log.warning('sentiment.init_error', err=str(e))
                return None
        # cache lookup
        if self._cache is not None:
            cached = self._cache.get(txt)
            if cached is not None:
                try:
                    # LRU move
                    self._cache.move_to_end(txt)
                except Exception:
                    pass
                return cached
        # threaded inference with timeout + latency measurement
        holder: Dict[str, Any] = {}
        exc: Dict[str, Exception] = {}
        import time as _t
        start_ts = _t.time()
        def _infer():
            try:
                holder['res'] = self._hf_pipeline(txt)  # type: ignore[call-arg]
            except Exception as ie:  # noqa: BLE001
                exc['e'] = ie
        th = threading.Thread(target=_infer, daemon=True)
        th.start()
        th.join(timeout=float(SENTIMENT_TIMEOUT_SEC) if SENTIMENT_TIMEOUT_SEC > 0 else None)
        if th.is_alive():
            with self._lock:
                self._skip_counts['timeout'] += 1
            _log.warning('sentiment.timeout', timeout=SENTIMENT_TIMEOUT_SEC)
            return None
        if 'e' in exc:
            with self._lock:
                self._skip_counts['infer_error'] += 1
            _log.warning('sentiment.infer_error', err=str(exc['e']))
            return None
        res = holder.get('res')
        if isinstance(res, list) and res:
            lab = res[0].get('label', '')
            score = float(res[0].get('score', 0.0))
            if lab.lower().startswith('neg'):
                val = -score
            elif lab.lower().startswith('pos'):
                val = score
            else:
                val = 0.0
            # latency logging
            try:
                from config import SENTIMENT_LATENCY_LOG_EVERY as _LAT_EVERY
            except Exception:
                _LAT_EVERY = 0
            if _LAT_EVERY > 0:
                dur = (_t.time() - start_ts) * 1000.0
                try:
                    # Ленивая инициализация массива латенсий (обрезаем чтобы не расти безгранично)
                    lat_list = getattr(self, '_lat_samples', None)
                    if lat_list is None:
                        lat_list = []
                        setattr(self, '_lat_samples', lat_list)
                    lat_list.append(dur)
                    if len(lat_list) > 5000:  # защитный предел
                        del lat_list[:len(lat_list)-4000]
                    cnt = getattr(self, '_lat_success_cnt', 0) + 1
                    setattr(self, '_lat_success_cnt', cnt)
                    total = float(getattr(self, '_lat_total', 0.0) + dur)
                    setattr(self, '_lat_total', total)
                    if cnt % _LAT_EVERY == 0:
                        mean_ms = total / cnt
                        # p95
                        try:
                            sorted_lat = sorted(lat_list)
                            idx = int(0.95 * (len(sorted_lat)-1)) if sorted_lat else 0
                            p95 = sorted_lat[idx] if sorted_lat else 0.0
                        except Exception:
                            p95 = 0.0
                        _log.log_metric_row({  # type: ignore[attr-defined]
                            'event': 'metrics.sentiment_latency',
                            'count': cnt,
                            'mean_ms': round(mean_ms, 2),
                            'p95_ms': round(p95, 2),
                            'last_ms': round(dur, 2),
                        })
                except Exception:
                    pass
            # Emit metrics.sentiment with latency_ms (single event for this inference)
            try:
                dur_ms_single = (_t.time() - start_ts) * 1000.0
                from .logging_bootstrap import get_logger as _glog
                _glog().log_metric_row({  # type: ignore[attr-defined]
                    'event': 'metrics.sentiment',
                    'value': float(max(-1.0, min(1.0, val))),
                    'source': 'hf',
                    'latency_ms': round(dur_ms_single, 2)
                })
            except Exception:
                pass
            # cache store
            if self._cache is not None:
                try:
                    self._cache[txt] = val
                    if len(self._cache) > SENTIMENT_CACHE_SIZE:
                        self._cache.popitem(last=False)
                except Exception:
                    pass
            return val
        return None

    # ----------------- Rule-based path -----------------
    def _rule_based(self, text: str) -> float:
        # Простая эвристика: позитивные/негативные токены (TODO: вынести словари в конфиг при расширении)
        lower = text.lower()
        pos_kw = [
            'good','great','спасибо','люблю','рад','happy','отлично','прекрасно','молодец','успех','приятно'
        ]
        neg_kw = [
            'bad','hate','ненавижу','плохо','ужас','страх','кошмар','ошибка','грусть','печаль','угроза'
        ]
        score = 0.0
        for w in pos_kw:
            if w in lower:
                score += 0.2
        for w in neg_kw:
            if w in lower:
                score -= 0.25
        # clamp
        if score > 1.0:
            score = 1.0
        if score < -1.0:
            score = -1.0
        return score


__all__ = ["SentimentAnalyzer"]
