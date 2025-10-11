"""SentimentPort abstraction (P3 T-P3-034 baseline implementation).

Goal: отделить интерфейс (порт) от конкретных адаптеров (rule-based / HF) и
обеспечить единый контракт для будущего расширения.

Contract:
  SentimentPort.analyze(text:str) -> float in [-1,1]
  Implementations MUST fail-soft (return 0.0 on internal errors) and never raise.

Adapters:
  - RuleBasedSentimentAdapter: минимальная эвристика, извлечённая из
    SentimentAnalyzer._rule_based (обратная совместимость).
  - HFSentimentAdapter: ленивое создание HF pipeline (использует config.SENTIMENT_MODEL)
    и таймаут через простой watchdog (пока без потоков — rely on transformers own timeout if any).

If transformers not installed, HFSentimentAdapter gracefully degrades to returning 0.0 and sets available=False.
"""
from __future__ import annotations
from typing import Protocol, Optional

try:  # structured logger optional
    from .logging_bootstrap import get_logger as _get_logger
    _log = _get_logger()
except Exception:  # pragma: no cover
    import logging
    _log = logging.getLogger(__name__)


class SentimentPort(Protocol):
    def analyze(self, text: str) -> float:  # noqa: D401
        """Return sentiment score in [-1,1]; fail-soft (never raise)."""
        ...


class RuleBasedSentimentAdapter:
    POS = ("хорош", "молодец", "отличн", "нрав", "спасибо", "умн", "круто")
    NEG = ("плохо", "ошиб", "угроз", "страх", "неправ", "останов")

    def analyze(self, text: str) -> float:  # type: ignore[override]
        try:
            t = (text or "")[:400].lower()
            score = 0.0
            for w in self.POS:
                if w in t:
                    score += 0.2
            for w in self.NEG:
                if w in t:
                    score -= 0.25
            return max(-1.0, min(1.0, score))
        except Exception:  # pragma: no cover
            return 0.0


class HFSentimentAdapter:
    def __init__(self, model_name: Optional[str] = None):
        from config import SENTIMENT_MODEL, USE_HF_SENTIMENT  # local import
        self._enabled = bool(USE_HF_SENTIMENT)
        self._model_name = model_name or SENTIMENT_MODEL
        self._pipe = None
        self.available = False

    def _lazy_init(self):
        if self._pipe is not None or not self._enabled:
            return
        try:
            from transformers import pipeline
            self._pipe = pipeline('sentiment-analysis', model=self._model_name)
            self.available = True
        except Exception as e:  # pragma: no cover
            try:
                _log.warning('sentiment.hf_init_failed', err=str(e))
            except Exception:
                pass
            self._pipe = None
            self.available = False

    def analyze(self, text: str) -> float:  # type: ignore[override]
        if not self._enabled:
            return 0.0
        self._lazy_init()
        if not self.available or self._pipe is None:
            return 0.0
        try:
            res = self._pipe((text or "")[:512])  # type: ignore[call-arg]
            if not res:
                return 0.0
            out = res[0]
            label = str(out.get('label','')).upper()
            score = float(out.get('score', 0.0))
            if 'NEG' in label:
                score = -score
            return max(-1.0, min(1.0, score))
        except Exception:  # pragma: no cover
            return 0.0


__all__ = ["SentimentPort", "RuleBasedSentimentAdapter", "HFSentimentAdapter"]
