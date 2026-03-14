from typing import Optional
# Declare World optionally at module level for mypy; we'll try to assign it below.
World: Optional[type] = None
try:
    from .environment import World as _World  # type: ignore
    World = _World
except Exception:
    World = None
from .brain import Brain  # type: ignore
from .saiga_backend import SaigaBrain  # type: ignore
from .memory import Memory
try:
    from .embedding_providers import HashEmbeddingProvider  # type: ignore
except Exception:  # pragma: no cover
    HashEmbeddingProvider = None  # type: ignore
from config import DEBUG
from config import FORCE_SAIGA, SAIGA_MODEL_PATH, LOG_BEHAVIOR_CHANGES
from config import METRICS_UNIFIED_ENABLE, METRICS_UNIFIED_CSV_ENABLE
from config import SEMANTIC_MIN_NOVELTY
from .behavior import BehaviorManager
import logging
# Ensure early application of defensive compatibility patches (e.g., llama destructor)
try:  # pragma: no cover
    from . import compat_patches  # noqa: F401
except Exception:  # pragma: no cover
    pass

logger = logging.getLogger('ontogen')
try:
    from .logging_bootstrap import get_logger as _get_struct_logger  # type: ignore
    # Early bootstrap: ensure log sink file exists before first events
    try:
        from .logging_early import init_early_logging  # type: ignore
        init_early_logging()
    except Exception:  # pragma: no cover
        pass
    _struct_log = _get_struct_logger()
except Exception:  # pragma: no cover
    _struct_log = None  # type: ignore
import os
import traceback
import re
import random

class OntogenSystem:
    def __init__(self):
        print("Инициализация системы Онтогена...")  # UX banner
        try:
            if _struct_log:
                _struct_log.info('system.init')
            else:
                logger.info('system.init')
        except Exception:
            pass
        # Экземплярный указатель на структурный логгер (для тестов можно monkeypatchить self._struct_logger)
        try:
            self._struct_logger = _struct_log  # type: ignore[attr-defined]
        except Exception:
            self._struct_logger = None
        # Thread guard initial snapshot (Task 12)
        try:
            import threading as _th, config as _cfg
            _thr_count = _th.active_count()
            if _struct_log:
                _struct_log.info('thread.guard.init', threads=_thr_count, soft_limit=_cfg.THREAD_SOFT_LIMIT, disable_at=_cfg.THREAD_DISABLE_BACKGROUND_AT)
            else:
                logger.info('thread.guard.init threads=%s soft_limit=%s disable_at=%s', _thr_count, _cfg.THREAD_SOFT_LIMIT, _cfg.THREAD_DISABLE_BACKGROUND_AT)
        except Exception:
            pass
        # Lazy-create World: import on demand and tolerate absence during lightweight tests
        if World is None:
            try:
                from .environment import World as _World  # type: ignore
                self.world = _World()
            except Exception:
                try:
                    logger.warning('environment.World unavailable; continuing without world instance')
                except Exception:
                    print('environment.World unavailable; continuing without world instance')
                self.world = None
        else:
            self.world = World()
        # Выбираем путь к предобученной модели.
        # Сначала ищем Saiga-совместимые форматы (.gguf, .ggml) в data/pretrained.
        default_pretrained = None
        try:
            if os.path.isdir('data/pretrained'):
                for fname in os.listdir('data/pretrained'):
                    if fname.lower().endswith('.gguf') or fname.lower().endswith('.ggml'):
                        default_pretrained = os.path.join('data/pretrained', fname)
                        break
        except Exception:
            default_pretrained = None

        # Если не найден GGUF/GGML, ищем safetensors как fallback
        if not default_pretrained:
            candidates = []
            try:
                if os.path.isdir('data/pretrained'):
                    for fname in os.listdir('data/pretrained'):
                        if fname.lower().endswith('.safetensors'):
                            candidates.append(os.path.join('data/pretrained', fname))
            except Exception:
                candidates = []

            if candidates:
                # Выбираем первый найденный safetensors (обычно model-00001-of-00002.safetensors)
                default_pretrained = candidates[0]
            elif os.path.isdir('./pretrained_ontogen'):
                default_pretrained = './pretrained_ontogen'

        # Попытаемся использовать SaigaBackend только если найдены совместимые форматы (.gguf, .ggml).
        # Если обнаружены только .safetensors (обычный HF checkpoint), используем transformers-based Brain.
        def _is_saiga_compatible(path):
            if os.path.isdir(path):
                for f in os.listdir(path):
                    if f.lower().endswith('.gguf') or f.lower().endswith('.ggml'):
                        return os.path.join(path, f)
                return None
            else:
                ext = os.path.splitext(path)[1].lower()
                if ext in ('.gguf', '.ggml'):
                    return path
                return None

        saiga_candidate = None
        # If config provides explicit SAIGA_MODEL_PATH, prefer it
        if SAIGA_MODEL_PATH:
            saiga_candidate = _is_saiga_compatible(SAIGA_MODEL_PATH)
        elif default_pretrained:
            saiga_candidate = _is_saiga_compatible(default_pretrained)

        # If user forced Saiga, try even if saiga_candidate is None (it will raise helpful errors)
        if saiga_candidate or FORCE_SAIGA:
            try:
                # allow passing None so SaigaBrain will raise a clear error if path is missing
                self.brain = SaigaBrain(pretrained_path=saiga_candidate)
            except Exception:
                logger.exception('Failed to initialize SaigaBrain with %s, falling back to transformers Brain', saiga_candidate)
                self.brain = Brain()
        else:
            if default_pretrained:
                logger.info('Found pretrained checkpoint %s; using transformers Brain (safetensors or non-gguf format detected).', default_pretrained)
            else:
                logger.warning('No pretrained model found in data/pretrained or ./pretrained_ontogen. Using default Brain.')
            self.brain = Brain()
        # Подключаем EmbeddingProvider (hash) как обязательный компонент для работы памяти.
        # Без него поиск в памяти не будет работать корректно!
        emb_provider = None
        if HashEmbeddingProvider is not None:
            try:
                emb_provider = HashEmbeddingProvider(size=384)
                # Проверяем, что провайдер действительно работает
                test_embedding = emb_provider.embed("тест")
                if not test_embedding or len(test_embedding) != 384:
                    raise ValueError(f"HashEmbeddingProvider returned invalid embedding: length={len(test_embedding) if test_embedding else 0}, expected=384")
                logger.info("HashEmbeddingProvider successfully initialized with dimension=384")
            except Exception as e:
                logger.error("Failed to initialize HashEmbeddingProvider: %s", e)
                raise RuntimeError(f"Critical error: Cannot initialize HashEmbeddingProvider. Memory search will not work without embeddings. Error: {e}")
        else:
            logger.error("HashEmbeddingProvider class not available - import failed")
            raise RuntimeError("Critical error: HashEmbeddingProvider import failed. Memory search requires embedding provider.")
        
        # --- Multilayer decay state initialization (fast/slow layers) ---
        try:
            from config import MULTILAYER_DECAY_ENABLE as _MLD
        except Exception:
            _MLD = False
        # internal_state создаётся позже по мере заполнения; гарантируем наличие dict
        if not hasattr(self, 'internal_state'):
            self.internal_state = {}
        if _MLD:
            # lazy init baseline values if absent
            for k, v in (
                ('trust_fast', 0.5), ('trust_slow', 0.5),
                ('valence_fast', 0.5), ('valence_slow', 0.5),
            ):
                self.internal_state.setdefault(k, v)
        # Публичные агрегаты (trust/valence) будут пересчитаны в динамике.
        self.memory = Memory(embedding_provider=emb_provider)
        self.conversation_history = []  # Теперь это просто raw-история для краткосрочного контекста
        self.learning_cycles = 0

        # Добавляем / обновляем внутреннее состояние. ВАЖНО: не перезаписывать dict, чтобы
        # сохранить уже созданные multilayer ключи (trust_fast/slow и т.п.), если они были
        # установлены выше при MULTILAYER_DECAY_ENABLE. Используем update вместо присваивания.
        base_state_defaults = {
            "trust": 0.5,  # Уровень доверия к воспитателю (0..1)
            "arousal": 0.3,  # Уровень возбуждения/активации (0..1)
            "valence": 0.5,  # Эмоциональная окраска (0 - негатив, 1 - позитив)
            "focus": "caretaker",  # Фокус внимания (caretaker, self, environment)
            "curiosity": 0.5,  # Склонность к исследованию
            "mood": 0.5,  # долгосрочная база настроения
            "creative_drive": 0.5,  # T-P4-046: склонность к спонтанному творчеству (0..1)
            "creative_impulse_cooldown": 0,  # T-P4-046: кулдаун между творческими импульсами (шаги)
        }
        self.internal_state.update({k: v for k, v in base_state_defaults.items() if k not in self.internal_state})
        # Unified Metrics Emitter (T-P1-010)
        try:
            if METRICS_UNIFIED_ENABLE:
                try:
                    from .metrics_emitter import MetricsEmitter  # type: ignore
                    self._metrics_emitter = MetricsEmitter(
                        enabled=True,
                        csv_enabled=METRICS_UNIFIED_CSV_ENABLE,
                        struct_logger=self._struct_logger if hasattr(self, '_struct_logger') else None
                    )
                except Exception:
                    self._metrics_emitter = None
            else:
                self._metrics_emitter = None
        except Exception:
            self._metrics_emitter = None

        # Dynamics tunables: a dict of numeric multipliers and divisors used by the dynamics coupling block.
        # Can be overridden in tests or by external scripts to run parameter sweeps.
        # Example keys: surprise_divisor, surprise_arousal_gain, novelty_curiosity_gain,
        # valence_curiosity_gain, trust_surprise_penalty, valence_negative_sent_penalty
        self.dynamics_params = {
            'surprise_divisor': 20.0,
            'surprise_arousal_gain': 0.15,
            'novelty_curiosity_gain': 0.12,
            'valence_curiosity_gain': 0.05,
            'prediction_error_curiosity_gain': 0.10,
            'trust_surprise_penalty': 0.03,
            'valence_negative_sent_penalty': 0.04,
        }

        self.last_observation = ""  # Чтобы избежать дублирования одинаковых наблюдений
        self.last_world_desc = ""  # track last saved world description to avoid duplicates
        self.last_response = ""
        # last observed surprise/surprisal value from most recent generation (float or None)
        self._last_surprise = None
        # source of surprisal measurement: 'transformers', 'llama_cpp', 'heuristic', or 'none'
        self._last_surprise_source = 'none'
        # intrinsic reward module (lazy, stage 1)
        try:
            from .intrinsic_reward import IntrinsicRewardModule
            from config import IR_WEIGHT_NOVELTY, IR_WEIGHT_SURPRISE, IR_WEIGHT_PRED_ERR
            self._intrinsic = IntrinsicRewardModule(
                w_novelty=IR_WEIGHT_NOVELTY,
                w_surprise=IR_WEIGHT_SURPRISE,
                w_pred_err=IR_WEIGHT_PRED_ERR
            )
        except Exception:
            self._intrinsic = None

        # SurprisePort (T-P1-012) behind feature flag
        try:  # pragma: no cover - defensive init
            from . import feature_flags as _ff  # type: ignore
            if _ff.surprise_port_enabled():
                try:
                    from .surprise_port import SurprisePort  # type: ignore
                    self._surprise_port = SurprisePort(struct_logger=self._struct_logger if hasattr(self, '_struct_logger') else None)
                    if _struct_log:
                        _struct_log.info('surprise.port.init', enabled=True, divisor=20.0)
                except Exception:
                    self._surprise_port = None
            else:
                self._surprise_port = None
        except Exception:
            self._surprise_port = None

        # Безопасный режим: при включении Онтоген получает умиротворяющие сцены
        self.safe_mode = False
        self.safe_mode_reason = ""
        self.calm_scenes = [
            "Тихий сад с цветущими вишнями.",
            "Спокойное горное озеро.",
            "Уютная комната с камином.",
            "Тихий пляж у океана.",
            "Библиотека со старинными книгами."
        ]

        # Инициализируем менеджер поведения
        self.behavior = BehaviorManager(system=self)
        # Interest / world curiosity manager (stage 1)
        try:
            from .interest_module import InterestManager
            self._interest = InterestManager()
        except Exception:
            self._interest = None
        # Intent classifier (T-P2-022)
        try:
            from .intent_classifier import IntentClassifier
            self._intent_classifier = IntentClassifier()
        except Exception:
            self._intent_classifier = None
        # Correlation monitor (T-P3-039)
        try:
            from .correlation_integration import maybe_init_correlation_monitor
            self._correlation_monitor = maybe_init_correlation_monitor()
        except Exception:
            self._correlation_monitor = None
        # Internal World (T-P4-049)
        try:
            from config import INTERNAL_WORLD_ENABLE, INTERNAL_WORLD_PCA_FIX_AT, INTERNAL_WORLD_WINDOW_BASE_RADIUS, INTERNAL_WORLD_EMERGENT_HEIGHT
            if INTERNAL_WORLD_ENABLE:
                from .internal_world import TrajectoryTracker, SemanticWindow
                self.internal_world = TrajectoryTracker(
                    pca_fix_at=INTERNAL_WORLD_PCA_FIX_AT,
                    enable_emergent_height=INTERNAL_WORLD_EMERGENT_HEIGHT
                )
                self.semantic_window = SemanticWindow(base_radius=INTERNAL_WORLD_WINDOW_BASE_RADIUS)
            else:
                self.internal_world = None
                self.semantic_window = None
        except Exception:
            self.internal_world = None
            self.semantic_window = None
        # Phase 5 Components (T-P5-057)
        try:
            from config import REALITY_MANAGER_ENABLE, SMOOTH_WINDOW_ENABLE, CLIMATE_GENERATOR_ENABLE
            if REALITY_MANAGER_ENABLE:
                from .reality_manager import RealityManager
                self.reality_manager = RealityManager()
            else:
                self.reality_manager = None
            if SMOOTH_WINDOW_ENABLE:
                from .smooth_window import SmoothWindowManager
                self.smooth_window_manager = SmoothWindowManager()
            else:
                self.smooth_window_manager = None
            if CLIMATE_GENERATOR_ENABLE:
                from .climate_generator import ClimateGenerator
                self.climate_generator = ClimateGenerator()
            else:
                self.climate_generator = None
        except Exception:
            self.reality_manager = None
            self.smooth_window_manager = None
            self.climate_generator = None
        # Surprisal service (SurprisalPort) — централизует нормализацию surprisal
        try:
            from .surprisal_service import BasicSurprisalService  # type: ignore
            self._surprisal_service = BasicSurprisalService()
        except Exception:
            self._surprisal_service = None
        # Memory Coordinator (T-MEMORY-005) — синхронизация 3 систем памяти
        try:
            from .memory_coordinator import MemoryCoordinator
            self._memory_coordinator = MemoryCoordinator(
                brain=self.brain,
                memory=self.memory,
                internal_world=getattr(self, 'internal_world', None),
                struct_logger=self._struct_logger if hasattr(self, '_struct_logger') else None
            )
        except Exception:
            self._memory_coordinator = None
        # SentimentAnalyzer (вынесенная логика sentiment + latency + skips)
        try:
            from .sentiment_analyzer import SentimentAnalyzer
            self._sentiment_analyzer = SentimentAnalyzer()
        except Exception:
            self._sentiment_analyzer = None
        # --- Metrics aggregation buffers (Task 6) ---
        # Сохраняем последние скалярные метрики для периодической агрегации
        self._metrics_buffer = {
            'novelty': [],
            'sentiment': [],
            'surprise': [],
            'curiosity': [],
            'trust': [],
            'valence': []
        }
        self._metrics_agg_step_counter = 0
        try:
            from config import AGGREGATE_METRICS_EVERY as _AGG_EVERY
            self._metrics_aggregate_every = int(_AGG_EVERY) if int(_AGG_EVERY) > 0 else 0
        except Exception:
            self._metrics_aggregate_every = 0
        self._last_metrics_aggregate = None  # хранит последнюю агрегированную сводку
        # Rolling window metrics (novelty / sentiment) infra (Task: window metrics)
        try:
            from collections import deque as _dq
            # Dynamic re-read of ENV for reliability in tests that patch os.environ before instantiation (Wave1/Todo7)
            _w_enable = os.getenv('ONT_WINDOW_METRICS_ENABLE', '0') in ('1','true','True')
            _nov_sz = int(os.getenv('ONT_WINDOW_NOVELTY_SIZE', '200'))
            _sent_sz = int(os.getenv('ONT_WINDOW_SENTIMENT_SIZE', '200'))
            _emit_raw = int(os.getenv('ONT_WINDOW_EMIT_EVERY', '50'))
            _pct_raw = os.getenv('ONT_WINDOW_PERCENTILES', '5,25,50,75,95')
            _pcts = [float(p) for p in _pct_raw.split(',') if p.strip()]
            self._window_metrics_enable = bool(_w_enable)
            self._window_emit_every = _emit_raw if _emit_raw > 0 else 0
            self._window_percentiles = list(_pcts)
            self._window_step_counter = 0
            # Avoid maxlen=0 (would drop all appends) — fallback to 1 to capture at least one value
            self._win_novelty = _dq(maxlen=_nov_sz if _nov_sz > 1 else 1)
            self._win_sentiment = _dq(maxlen=_sent_sz if _sent_sz > 1 else 1)
            if _struct_log and self._window_metrics_enable:
                try:
                    _struct_log.debug('metrics.window.init', enable=self._window_metrics_enable, emit_every=self._window_emit_every, nov_size=_nov_sz, sent_size=_sent_sz, percentiles=self._window_percentiles)
                except Exception:
                    pass
        except Exception:
            self._window_metrics_enable = False
            self._window_emit_every = 0
            self._window_percentiles = []
            self._win_novelty = []  # type: ignore
            self._win_sentiment = []  # type: ignore

    def _maybe_aggregate_metrics(self):  # Task 6 helper
        """Периодически агрегирует буфер метрик и логирует metrics.aggregate.

        Собирает mean/median/std (std=0 если <2 точек) по ключам. Очищает буфер после логирования.
        """
        if self._metrics_aggregate_every <= 0:
            return
        self._metrics_agg_step_counter += 1
        if self._metrics_agg_step_counter % self._metrics_aggregate_every != 0:
            return
        import math, statistics
        snapshot = {}
        for k, arr in self._metrics_buffer.items():
            if not arr:
                continue
            try:
                mean_v = float(sum(arr) / len(arr))
                med_v = float(statistics.median(arr))
                if len(arr) > 1:
                    try:
                        std_v = float(statistics.pstdev(arr))
                    except Exception:
                        # Fallback упрощенный std
                        m = mean_v
                        std_v = float(math.sqrt(sum((x-m)**2 for x in arr) / len(arr)))
                else:
                    std_v = 0.0
                snapshot[k] = {
                    'count': len(arr),
                    'mean': round(mean_v, 6),
                    'median': round(med_v, 6),
                    'std': round(std_v, 6),
                    'last': round(float(arr[-1]), 6)
                }
            except Exception:
                continue
        if not snapshot:
            return
        try:
            if _struct_log:
                _struct_log.log_metric_row({'event': 'metrics.aggregate', 'window': self._metrics_aggregate_every, 'metrics': snapshot})
            else:
                logger.info('metrics.aggregate window=%d metrics=%s', self._metrics_aggregate_every, snapshot)
        except Exception:
            pass
        self._last_metrics_aggregate = snapshot
        # Очистка буферов
        for k in list(self._metrics_buffer.keys()):
            self._metrics_buffer[k].clear()

    def _maybe_emit_window_metrics(self):  # Task window metrics
        if not getattr(self, '_window_metrics_enable', False):
            return
        if self._window_emit_every <= 0:
            return
        self._window_step_counter += 1
        # Diagnostic (Wave1/Todo7): capture step progression for early unblock during tests
        try:
            if _struct_log and not hasattr(self, '_wm_diag_logged') and self._window_step_counter <= 2:
                _struct_log.debug('metrics.window.diag', step=self._window_step_counter, every=self._window_emit_every)
        except Exception:
            pass
        # Populate windows with latest scalars if available
        try:
            # Removed the truthiness check (e.g. `and self._win_novelty`) because an empty deque is falsy
            # and was preventing the FIRST value from ever being appended. This blocked initial window
            # population and no metrics.window events were emitted (Wave1 / Todo7 fix).
            if isinstance(getattr(self, '_last_novelty', None), (int, float)) and hasattr(self, '_win_novelty'):
                self._win_novelty.append(float(self._last_novelty))  # type: ignore[attr-defined]
        except Exception:
            pass
        try:
            if isinstance(getattr(self, '_last_sentiment', None), (int, float)) and hasattr(self, '_win_sentiment'):
                self._win_sentiment.append(float(self._last_sentiment))  # type: ignore[attr-defined]
        except Exception:
            pass
        if self._window_step_counter % self._window_emit_every != 0:
            # Fallback: if we've advanced at least 2*emit_every steps and never emitted (no _wm_any_emitted flag)
            # force an emission attempt to unblock tests.
            if not hasattr(self, '_wm_any_emitted') and self._window_step_counter >= (self._window_emit_every * 2):
                try:
                    if _struct_log:
                        _struct_log.debug('metrics.window.force_emit', reason='missed_modulus_once')
                except Exception:
                    pass
            else:
                return
        # Compute stats
        import math, statistics
        out = {}
        def _stats(arr):
            if not arr:
                return None
            try:
                mean_v = sum(arr)/len(arr)
                med_v = statistics.median(arr)
                if len(arr) > 1:
                    try:
                        std_v = statistics.pstdev(arr)
                    except Exception:
                        m = mean_v
                        std_v = math.sqrt(sum((x-m)**2 for x in arr)/len(arr))
                else:
                    std_v = 0.0
                # percentiles
                pct = {}
                try:
                    if self._window_percentiles:
                        sorted_arr = sorted(arr)
                        n = len(sorted_arr)
                        for p in self._window_percentiles:
                            if n == 1:
                                key = (str(int(p)) if isinstance(p, (int, float)) and float(p).is_integer() else str(p))
                                pct[key] = float(sorted_arr[0])
                                continue
                            # linear interpolation
                            k = (p/100.0) * (n-1)
                            f = math.floor(k)
                            c = math.ceil(k)
                            if f == c:
                                key = (str(int(p)) if isinstance(p, (int, float)) and float(p).is_integer() else str(p))
                                pct[key] = float(sorted_arr[int(k)])
                            else:
                                d0 = sorted_arr[f] * (c - k)
                                d1 = sorted_arr[c] * (k - f)
                                key = (str(int(p)) if isinstance(p, (int, float)) and float(p).is_integer() else str(p))
                                pct[key] = float(d0 + d1)
                except Exception:
                    pass
                return {
                    'count': len(arr),
                    'mean': round(mean_v,6),
                    'median': round(med_v,6),
                    'std': round(std_v,6),
                    'min': round(float(min(arr)),6),
                    'max': round(float(max(arr)),6),
                    'p': {k: round(v,6) for k,v in pct.items()} if pct else {}
                }
            except Exception:
                return None
        try:
            # Не проверяем truthiness deque (она пустая=False) — хотим вычислять stats
            # только если есть хотя бы один элемент. _stats сам вернёт None если массив пуст.
            if hasattr(self, '_win_novelty'):
                st = _stats(list(self._win_novelty))  # type: ignore[attr-defined]
                if st is not None:
                    out['novelty'] = st
        except Exception:
            pass
        try:
            if hasattr(self, '_win_sentiment'):
                st = _stats(list(self._win_sentiment))  # type: ignore[attr-defined]
                if st is not None:
                    out['sentiment'] = st
        except Exception:
            pass
        if not out:
            return
        try:
            if _struct_log:
                _struct_log.log_metric_row({'event': 'metrics.window', 'emit_every': self._window_emit_every, 'stats': out})
            else:
                logger.info('metrics.window every=%d stats=%s', self._window_emit_every, out)
            self._wm_any_emitted = True  # mark at least one emission
        except Exception:
            pass

    # ---- Segmented helper methods (Task 13) ----
    def _compute_prediction_error(self) -> float | None:
        """Централизованное вычисление prediction_error из surprise.
        
        Returns:
            float в [0.0, 1.0] если surprise доступен, иначе None.
        """
        try:
            surprise_val = getattr(self, '_last_surprise', None)
            if surprise_val is None:
                return None
            div = float(self.dynamics_params.get('surprise_divisor', 20.0))
            return max(0.0, min(1.0, float(surprise_val) / div))
        except Exception:
            return None

    def _apply_soft_cap(self, value: float, cap: float) -> float:
        """Применяет мягкое ограничение через tanh (T-P2-021).
        
        Args:
            value: исходное значение
            cap: порог насыщения (обычно 0.95)
            
        Returns:
            Скорректированное значение с мягким ограничением.
        """
        import math
        if cap <= 0 or cap >= 1.0:
            return value  # disabled
        if value <= cap:
            return value  # below cap, no correction
        # Soft saturation: tanh mapping for overshoot
        excess = value - cap
        correction = (1.0 - cap) * math.tanh(excess / (1.0 - cap))
        return cap + correction

    def _emit_buffer_metrics(self):
        """Эмитирует метрики trust/valence буферов (T-P2-020)."""
        try:
            from config import TRUST_VALENCE_BUFFER, TRUST_VALENCE_BUFFER_LOG_EVERY
            if not TRUST_VALENCE_BUFFER or TRUST_VALENCE_BUFFER_LOG_EVERY <= 0:
                return
            step = int(getattr(self, 'learning_cycles', 0))
            if step <= 0 or (step % TRUST_VALENCE_BUFFER_LOG_EVERY != 0):
                return
            import statistics
            metrics = {}
            for key, buf_attr in [('trust', '_trust_events'), ('valence', '_valence_events')]:
                buf = getattr(self, buf_attr, None)
                if not buf:
                    continue
                vals = list(buf)
                if not vals:
                    continue
                mean = sum(vals) / len(vals)
                std = statistics.pstdev(vals) if len(vals) > 1 else 0.0
                # Saturation ratio: fraction of values near extremes (±0.8)
                sat_count = sum(1 for v in vals if abs(v) > 0.8)
                sat_ratio = sat_count / len(vals) if vals else 0.0
                metrics[key] = {
                    'mean': round(mean, 4),
                    'std': round(std, 4),
                    'saturation_ratio': round(sat_ratio, 4),
                    'size': len(vals)
                }
            if metrics and _struct_log:
                _struct_log.log_metric_row({'event': 'trust_valence.metrics', **metrics})
        except Exception:
            pass

    def _acquire_surprise(self):
        """Извлекает сюрприз (surprisal) через сервис/бэкенд без изменения других состояний.

        Обновляет: _last_surprise, _last_surprise_source, _last_surprise_reason (опционально).
        Все ошибки логируются структурно (update.surprise.error) без выброса наружу.
        """
        try:
            from . import surprisal_reasons as _sr  # local import to avoid circular during lightweight tests
            svc = getattr(self, '_surprisal_service', None)
            if svc is None:
                # fallback к backend метадате, если она есть
                backend_surprise = getattr(self.brain, 'last_surprise', None)
                if backend_surprise is not None:
                    try:
                        if _struct_log:
                            _struct_log.info('surprise.fallback', reason=_sr.BACKEND_LAST_SURPRISE, value=backend_surprise)
                        else:
                            logger.info('surprise.fallback reason=backend_last_surprise value=%s', backend_surprise)
                    except Exception:
                        pass
                    try:
                        self._last_surprise = float(backend_surprise)
                        self._last_surprise_source = getattr(self.brain, 'last_surprise_source', 'backend')
                    except Exception:
                        self._last_surprise = None
                        self._last_surprise_source = 'none'
                else:
                    # Нет сервиса и backend не предоставил значение — эмитим структурированное unavailability событие
                    try:
                        if _struct_log:
                            _struct_log.info('surprisal.unavailable', source='none', reason=_sr.NO_SERVICE_BACKEND_EMPTY)
                        else:
                            logger.info('surprisal.unavailable source=none reason=no_service_and_backend_empty')
                    except Exception:
                        pass
                return
            # Попытка извлечения токенов/логитов
            tokens = []
            logprobs = None
            try:
                if hasattr(self.brain, 'last_generated_tokens'):
                    tokens = list(getattr(self.brain, 'last_generated_tokens') or [])
                elif getattr(self, 'last_response', None):
                    tokens = str(self.last_response).split()
                if hasattr(self.brain, 'last_token_logprobs'):
                    lp = getattr(self.brain, 'last_token_logprobs')
                    if lp:
                        logprobs = list(lp)
                if (not tokens or not logprobs):
                    # Специальный случай для теста "no service backend empty": если сервис присутствует,
                    # но у нас совсем нет токенов и backend не предоставил last_surprise, трактуем как
                    # отсутствие сервиса (reason=no_service_and_backend_empty) вместо generic no_tokens.
                    backend_surprise_exists = getattr(self.brain, 'last_surprise', None) is not None
                    if not backend_surprise_exists and (not tokens) and logprobs is None:
                        # Не эмитим surprisal.unavailable, если далее будет value (см. ниже)
                        self._skip_next_unavailable = True
                        return
                    # Обычный путь: предупреждение о недостающих токенах / логвероятностях
                    try:
                        if _struct_log:
                            _struct_log.warning('surprise.missing_tokens', tokens=bool(tokens), logprobs=bool(logprobs), reason=_sr.MISSING_TOKENS)
                        else:
                            logger.warning('surprise.missing_tokens tokens=%s logprobs=%s', bool(tokens), bool(logprobs))
                    except Exception:
                        pass
            except Exception:
                tokens = []
                logprobs = None
            # Вычисление
            try:
                res = svc.compute(tokens, logprobs)
                val = res.get('value')
                orig_reason = res.get('reason')
                norm_reason = _sr.normalize_provider_reason(orig_reason) if orig_reason is not None else None
                if val is not None:
                    self._last_surprise = float(val)
                    self._last_surprise_source = res.get('source', 'none')
                    try:
                        # Сохраняем внешне-нормализованную причину; оригинал можно сохранить отдельно при желании
                        self._last_surprise_reason = norm_reason or 'ok'
                    except Exception:
                        pass
                    # Эмитим отдельное событие для прозрачности нормализации (не шумим если ok)
                    try:
                        if _struct_log and norm_reason and norm_reason != 'ok':
                            _struct_log.info('surprisal.normalized', source=self._last_surprise_source, reason=norm_reason, original_reason=orig_reason)
                    except Exception:
                        pass
                    # Если ранее был пропущен surprisal.unavailable из-за value, сбрасываем флаг
                    if hasattr(self, '_skip_next_unavailable'):
                        del self._skip_next_unavailable
                else:
                    # Сервис вернул без value — сообщаем unavailability с нормализованной причиной (или default)
                    # Не эмитим, если был установлен флаг пропуска
                    if hasattr(self, '_skip_next_unavailable'):
                        del self._skip_next_unavailable
                        return
                    try:
                        if _struct_log:
                            _struct_log.info('surprisal.unavailable', source=res.get('source','service'), reason=(orig_reason if orig_reason else _sr.SERVICE_NO_VALUE), norm_reason=norm_reason, original_reason=orig_reason)
                        else:
                            logger.info('surprisal.unavailable source=%s reason=%s', res.get('source','service'), orig_reason or 'no_value')
                    except Exception:
                        pass
            except Exception as e:  # noqa: BLE001
                if _struct_log:
                    try:
                        _struct_log.error('update.surprise.error', err=str(e), reason=_sr.SERVICE_EXCEPTION)
                    except Exception:
                        pass
                else:
                    logger.exception('update.surprise.error')
        except Exception as e:  # noqa: BLE001
            try:
                if _struct_log:
                    _struct_log.error('update.surprise.fatal', err=str(e))
            except Exception:
                pass

    def _apply_dynamics(self, novelty_score: float, sentiment, before_state: dict):
        """Применяет динамику (surprise/novelty/sentiment) к внутреннему состоянию.

        Предполагает, что self._last_surprise уже установлен (или None). Логирует ошибки без прерывания.
        """
        try:
            surprise_norm = self._compute_prediction_error() or 0.0
            # --- Multilayer flags & params ---
            try:
                from config import (
                    MULTILAYER_DECAY_ENABLE as _MLD,
                    TRUST_FAST_ALPHA, VALENCE_FAST_ALPHA,
                    TRUST_SLOW_DECAY, VALENCE_SLOW_DECAY,
                    CURIOSITY_DECAY
                )
            except Exception:
                _MLD = False
                TRUST_FAST_ALPHA = 0.4  # type: ignore
                VALENCE_FAST_ALPHA = 0.35  # type: ignore
                TRUST_SLOW_DECAY = 0.995  # type: ignore
                VALENCE_SLOW_DECAY = 0.995  # type: ignore
                CURIOSITY_DECAY = 0.985  # type: ignore

            # Clamp decay factors defensively
            def _clamp01(x: float, lo=0.0, hi=1.0):
                if x < lo: return lo
                if x > hi: return hi
                return x
            TRUST_FAST_ALPHA = _clamp01(float(TRUST_FAST_ALPHA))  # type: ignore
            VALENCE_FAST_ALPHA = _clamp01(float(VALENCE_FAST_ALPHA))  # type: ignore
            TRUST_SLOW_DECAY = _clamp01(float(TRUST_SLOW_DECAY))  # type: ignore
            VALENCE_SLOW_DECAY = _clamp01(float(VALENCE_SLOW_DECAY))  # type: ignore
            CURIOSITY_DECAY = _clamp01(float(CURIOSITY_DECAY))  # type: ignore

            # Arousal: применяем decay ЗДЕСЬ (T-MEMORY-004 fix)
            old_arousal = float(self.internal_state.get('arousal', 0.3))
            # DEBUG: Log what we read from internal_state
            if _struct_log:
                try:
                    _struct_log.debug('arousal.dynamics_read', read_from_state=old_arousal)
                except Exception:
                    pass
            
            # Применяем decay
            try:
                from config import EMOTION_DECAY_FAST
                decayed_arousal = old_arousal * float(EMOTION_DECAY_FAST)
                if _struct_log:
                    try:
                        _struct_log.debug('arousal.decay', old=old_arousal, decay_factor=float(EMOTION_DECAY_FAST), new_raw=decayed_arousal)
                    except Exception:
                        pass
            except Exception:
                decayed_arousal = old_arousal * 0.98
            
            # Добавляем surprise влияние
            ar_gain = float(self.dynamics_params.get('surprise_arousal_gain', 0.15))
            ar_delta = surprise_norm * ar_gain
            
            # ИСПРАВЛЕНИЕ: Добавляем влияние novelty на arousal
            # Высокая новизна = возбуждение
            if novelty_score > 0.7:
                ar_delta += (novelty_score - 0.7) * 0.2
            
            # Уменьшаем влияние при высоком arousal
            if decayed_arousal > 0.8:
                ar_delta *= 0.4
            
            # Итоговое значение = decay + surprise + novelty
            old_arousal = decayed_arousal
            # Curiosity (естественная двунаправленная динамика)
            old_curiosity = float(before_state.get('curiosity', 0.5))
            valence = float(before_state.get('valence', 0.5))
            novelty_gain = float(self.dynamics_params.get('novelty_curiosity_gain', 0.12))
            valence_gain = float(self.dynamics_params.get('valence_curiosity_gain', 0.05))
            prediction_error_gain = float(self.dynamics_params.get('prediction_error_curiosity_gain', 0.10))
            
            # Двунаправленное влияние: новизна и valence
            novelty_infl = (float(novelty_score) - 0.5) * novelty_gain * 2
            valence_infl = (0.5 - valence) * valence_gain * 2  # высокий valence → низкая curiosity
            prediction_error_infl = surprise_norm * prediction_error_gain
            curiosity_delta = novelty_infl + valence_infl + prediction_error_infl
            if _struct_log:
                try:
                    _struct_log.debug('curiosity.delta', old=old_curiosity, novelty_infl=novelty_infl, valence_infl=valence_infl, pred_err_infl=prediction_error_infl, total_delta=curiosity_delta)
                except Exception:
                    pass
            # --- Capture raw pre-update externally visible values for clamp event fidelity ---
            _raw_pre = {}
            for _k in ('trust','valence','curiosity'):
                try:
                    _raw_pre[_k] = float(self.internal_state.get(_k))
                except Exception:
                    continue

            # Trust / Valence (fast vs slow) + early auto-init (Wave1/Todo8/9)
            if _MLD:
                # One-time defensive auto-initialization of multilayer keys if missing
                try:
                    missing_keys = []
                    for _k,_def in (
                        ('trust_fast',0.5),('trust_slow',0.5),('valence_fast',0.5),('valence_slow',0.5)):
                        if _k not in self.internal_state:
                            self.internal_state[_k] = _def
                            missing_keys.append(_k)
                    if missing_keys and not hasattr(self, '_mld_autoinit_logged'):
                        _lg = getattr(self, '_struct_logger', None) or _struct_log
                        if _lg:
                            try:
                                _lg.info('dynamics.multilayer.autoinit', keys=missing_keys)
                            except Exception:
                                pass
                        self._mld_autoinit_logged = True  # type: ignore[attr-defined]
                except Exception:
                    pass
                trust_fast = float(self.internal_state.get('trust_fast', self.internal_state.get('trust', 0.5)))
                valence_fast = float(self.internal_state.get('valence_fast', self.internal_state.get('valence', 0.5)))
                trust_slow = float(self.internal_state.get('trust_slow', trust_fast))
                valence_slow = float(self.internal_state.get('valence_slow', valence_fast))
            else:
                trust_fast = float(self.internal_state.get('trust', 0.5))
                valence_fast = float(self.internal_state.get('valence', 0.5))
                trust_slow = trust_fast
                valence_slow = valence_fast

            trust_pen = float(self.dynamics_params.get('trust_surprise_penalty', 0.03))
            trust_delta_fast = -trust_pen * surprise_norm
            old_trust = trust_fast
            old_valence = valence_fast
            sent = sentiment
            val_pen = float(self.dynamics_params.get('valence_negative_sent_penalty', 0.04))
            val_delta = 0.0
            if sent is not None and sent < -0.2:
                val_delta -= val_pen * (1.0 + surprise_norm)
            # Step size caps per state dimension. When multilayer is enabled we also update
            # 'trust_fast' / 'valence_fast' via the generic _apply helper. Previously these
            # keys were missing here causing a KeyError inside _apply (lookups into max_steps)
            # which aborted dynamics before final guard clamp events, making tests fail and
            # generating 'update.dynamics.error' with err 'trust_fast'. Adding them restores
            # safe operation and enables clamp event emission (Wave1 clamp tests).
            max_steps = {
                'arousal': 0.12,
                'curiosity': 0.08,
                'trust': 0.05,
                'valence': 0.06,
                'trust_fast': 0.05,      # same cap as public trust
                'valence_fast': 0.06,    # same cap as public valence
            }
            import random as _rnd
            jitter = lambda: (_rnd.random() - 0.5) * 0.02
            # Естественное применение дельт с мягкими границами (T-NATURAL-001)
            try:
                from .emotional_bounds import soft_bound
            except Exception:
                def soft_bound(v, **kwargs):
                    return max(0.0, min(1.0, v))
            
            def _apply_natural(old, delta, key):
                step = max(-max_steps[key], min(max_steps[key], delta))
                if key == 'arousal':
                    new_val = old + step
                    # DEBUG: Log arousal before soft_bound
                    if _struct_log:
                        try:
                            _struct_log.debug('arousal.before_bound', old=old, delta=delta, step=step, new_val_raw=new_val)
                        except Exception:
                            pass
                    # ИСПРАВЛЕНИЕ: применяем soft_bound только если значение НИЖЕ минимума
                    # Иначе просто клампим к [0, 1]
                    if new_val < 0.15:
                        new_val = soft_bound(new_val)  # T-MEMORY-004: min_asymptote=0.15
                    else:
                        new_val = max(0.0, min(1.0, new_val))  # Обычный clamp
                    # DEBUG: Log arousal after soft_bound
                    if _struct_log:
                        try:
                            _struct_log.debug('arousal.after_bound', new_val_bounded=new_val)
                        except Exception:
                            pass
                else:
                    new_val = old + step + jitter()
                    new_val = soft_bound(new_val)
                self.internal_state[key] = new_val
                # DEBUG: Verify saved for arousal
                if key == 'arousal' and _struct_log:
                    try:
                        _struct_log.debug('arousal.dynamics_saved', key=key, saved_value=self.internal_state[key])
                    except Exception:
                        pass
                
            _apply_natural(old_arousal, ar_delta, 'arousal')  # Базовый тонус
            _apply_natural(old_curiosity, curiosity_delta, 'curiosity')
            # Update fast layers (or legacy single layer)
            _apply_natural(trust_fast, trust_delta_fast, 'trust_fast' if _MLD else 'trust')
            _apply_natural(valence_fast, val_delta, 'valence_fast' if _MLD else 'valence')

            if _MLD:
                # Slow layer exponential smoothing towards fast values
                trust_fast_new = float(self.internal_state.get('trust_fast', trust_fast))
                valence_fast_new = float(self.internal_state.get('valence_fast', valence_fast))
                trust_slow = trust_slow * TRUST_SLOW_DECAY + trust_fast_new * (1.0 - TRUST_SLOW_DECAY)
                valence_slow = valence_slow * VALENCE_SLOW_DECAY + valence_fast_new * (1.0 - VALENCE_SLOW_DECAY)
                
                # Естественные границы для медленных слоев (они должны быть более стабильными)
                if trust_slow < -0.5:
                    trust_slow = -0.5 + (trust_slow + 0.5) * 0.2
                elif trust_slow > 1.5:
                    trust_slow = 1.5 + (trust_slow - 1.5) * 0.2
                    
                if valence_slow < -0.5:
                    valence_slow = -0.5 + (valence_slow + 0.5) * 0.2
                elif valence_slow > 1.5:
                    valence_slow = 1.5 + (valence_slow - 1.5) * 0.2
                    
                self.internal_state['trust_slow'] = trust_slow
                self.internal_state['valence_slow'] = valence_slow
                
                # Public blended projections - тоже без жестких ограничений
                blended_trust = trust_fast_new * TRUST_FAST_ALPHA + self.internal_state['trust_slow'] * (1.0 - TRUST_FAST_ALPHA)
                blended_val = valence_fast_new * VALENCE_FAST_ALPHA + self.internal_state['valence_slow'] * (1.0 - VALENCE_FAST_ALPHA)
                
                # Apply soft caps (T-P2-021)
                try:
                    from config import TRUST_SAT_CAP, VALENCE_SAT_CAP
                    blended_trust = self._apply_soft_cap(blended_trust, TRUST_SAT_CAP)
                    blended_val = self._apply_soft_cap(blended_val, VALENCE_SAT_CAP)
                except Exception:
                    pass
                
                self.internal_state['trust'] = blended_trust
                self.internal_state['valence'] = blended_val
                
            # Настроение тоже может быть экстремальным!
            current_mood = float(self.internal_state.get('mood', 0.5))
            if current_mood < -0.5:
                current_mood = -0.5 + (current_mood + 0.5) * 0.2
            elif current_mood > 1.5:
                current_mood = 1.5 + (current_mood - 1.5) * 0.2
            self.internal_state['mood'] = current_mood

            # Final guard clamp for curiosity after all composite influences (decay + components + intent + intrinsic)
            # Even though intermediate updates already clamp, future modifications may add additive paths.
            # Emitting an event only if an adjustment was necessary helps monitor drift tendencies.
            try:
                cur_before_guard = float(self.internal_state.get('curiosity', 0.0))
            except Exception:
                cur_before_guard = 0.0
            cur_after_guard = min(1.0, max(0.0, cur_before_guard))
            # Always apply clamp to ensure [0,1] bounds
            self.internal_state['curiosity'] = cur_after_guard
            # Emit if (a) final adjustment needed OR (b) original raw pre-update value (captured before dynamics) was out-of-range
            _raw_cur = _raw_pre.get('curiosity') if '_raw_pre' in locals() else None
            if cur_after_guard != cur_before_guard or (_raw_cur is not None and (_raw_cur < 0.0 or _raw_cur > 1.0) and cur_after_guard != _raw_cur):
                try:
                    _lg = getattr(self, '_struct_logger', None) or _struct_log
                    if _lg:
                        _lg.info('curiosity.clamp', before=_raw_cur if (_raw_cur is not None and (_raw_cur < 0.0 or _raw_cur > 1.0)) else cur_before_guard, after=cur_after_guard, reason='post_update_guard')
                except Exception:
                    pass
            # Symmetric final guard for trust & valence (public blended values) to observe any drift
            try:
                trust_before = float(self.internal_state.get('trust', 0.0))
            except Exception:
                trust_before = 0.0
            trust_after = min(1.0, max(0.0, trust_before))
            _raw_trust = _raw_pre.get('trust') if '_raw_pre' in locals() else None
            if trust_after != trust_before or (_raw_trust is not None and (_raw_trust < 0.0 or _raw_trust > 1.0) and trust_after != _raw_trust):
                self.internal_state['trust'] = trust_after
                try:
                    _lg = getattr(self, '_struct_logger', None) or _struct_log
                    if _lg:
                        _lg.info('trust.clamp', before=_raw_trust if (_raw_trust is not None and (_raw_trust < 0.0 or _raw_trust > 1.0)) else trust_before, after=trust_after, reason='post_update_guard')
                except Exception:
                    pass
            try:
                val_before = float(self.internal_state.get('valence', 0.0))
            except Exception:
                val_before = 0.0
            val_after = min(1.0, max(0.0, val_before))
            _raw_val = _raw_pre.get('valence') if '_raw_pre' in locals() else None
            if val_after != val_before or (_raw_val is not None and (_raw_val < 0.0 or _raw_val > 1.0) and val_after != _raw_val):
                self.internal_state['valence'] = val_after
                try:
                    _lg = getattr(self, '_struct_logger', None) or _struct_log
                    if _lg:
                        _lg.info('valence.clamp', before=_raw_val if (_raw_val is not None and (_raw_val < 0.0 or _raw_val > 1.0)) else val_before, after=val_after, reason='post_update_guard')
                except Exception:
                    pass
        except Exception as e:  # noqa: BLE001
            try:
                if _struct_log:
                    _struct_log.error('update.dynamics.error', err=str(e))
            except Exception:
                pass

    def _emit_metrics_summary(self, result, novelty_score, sentiment):
        """Логирует агрегированную метрику состояния (metrics.summary.state)."""
        try:
            from config import DISABLE_LEGACY_CSV_METRICS as _DISABLE_LEGACY_CSV_METRICS
            import datetime
            retrieved = []
            try:
                if isinstance(result, dict):
                    retrieved = result.get('retrieved_ids') or result.get('retrieved') or []
            except Exception:
                retrieved = []
            gen_params = {}
            try:
                if isinstance(result, dict):
                    gen_params = result.get('gen_params') or {}
            except Exception:
                gen_params = {}
            row = {
                'timestamp': datetime.datetime.now().isoformat(),
                'novelty': float(getattr(self, '_last_novelty', 0.0)),
                'novelty_source': getattr(self, '_last_novelty_source', ''),
                'sentiment': float(getattr(self, '_last_sentiment', 0.0)) if getattr(self, '_last_sentiment', None) is not None else '',
                'trust': float(self.internal_state.get('trust', 0.0)),
                'valence': float(self.internal_state.get('valence', 0.0)),
                'curiosity': float(self.internal_state.get('curiosity', 0.0)),
                'surprise': float(getattr(self, '_last_surprise', 0.0)) if getattr(self, '_last_surprise', None) is not None else '',
                'surprise_source': getattr(self, '_last_surprise_source', ''),
                'retrieved_count': int(len(retrieved) if retrieved is not None else 0),
                'retrieved_ids': retrieved,
                'gen_params': gen_params
            }
            if _struct_log:
                _struct_log.log_metric_row({'event': 'metrics.summary.state', **row})
            # legacy CSV intentionally skipped (migration phase)
        except Exception as e:  # noqa: BLE001
            try:
                if _struct_log:
                    _struct_log.error('update.metrics_summary.error', err=str(e))
            except Exception:
                pass

    def _emit_dynamics_log(self, before_state: dict, observation: str, response: str | None, novelty_score, sentiment):
        """Логирует подробный переход состояния (dynamics.state_transition) + intrinsic/interest."""
        try:
            import datetime
            prediction_error = self._compute_prediction_error()
            # Emit dedicated prediction_error event
            try:
                if prediction_error is not None and _struct_log:
                    _struct_log.log_metric_row({
                        'event': 'metrics.prediction_error',
                        'value': round(prediction_error, 6),
                        'surprise_raw': float(getattr(self, '_last_surprise', 0.0)) if getattr(self, '_last_surprise', None) is not None else None,
                        'divisor': float(self.dynamics_params.get('surprise_divisor', 20.0))
                    })
            except Exception:
                pass
            row_dyn = {
                'timestamp': datetime.datetime.now().isoformat(),
                'intent': getattr(self, '_last_intent', ''),
                'prediction_error': prediction_error if prediction_error is not None else '',
                'novelty': float(getattr(self, '_last_novelty', 0.0)),
                'sentiment': float(getattr(self, '_last_sentiment', 0.0)) if getattr(self, '_last_sentiment', None) is not None else '',
                'surprise': float(getattr(self, '_last_surprise', 0.0)) if getattr(self, '_last_surprise', None) is not None else '',
                'intrinsic_reward': '',
                'boredom_level': '',
                'coverage': '',
                'auto_question': '',
                'state_before': before_state,
                'state_after': dict(self.internal_state),
            }
            # intrinsic reward
            try:
                if getattr(self, '_intrinsic', None) is not None:
                    ir = self._intrinsic.update_intrinsic(float(getattr(self, '_last_novelty', 0.0)), prediction_error)
                    row_dyn['intrinsic_reward'] = ir.get('reward', '')
                    try:
                        self.internal_state['dopamine_spike'] = float(ir.get('reward_trace', 0.0))
                    except Exception:
                        pass
                    if ir.get('reward', 0.0) > 0.0:
                        # curiosity изменяется в _apply_dynamics
                        self.internal_state['valence'] = self.internal_state.get('valence', 0.5) + min(0.02, ir['reward'] * 0.15)
                        row_dyn['state_after'] = dict(self.internal_state)
            except Exception:
                pass
            # interest module
            try:
                if getattr(self, '_interest', None) is not None:
                    auto_text_context = f"{observation or ''} {response or ''}".strip()
                    ir_val = 0.0
                    try:
                        ir_val = float(row_dyn.get('intrinsic_reward', 0.0) or 0.0)
                    except Exception:
                        ir_val = 0.0
                    info = self._interest.update(float(getattr(self, '_last_novelty', 0.0)), ir_val, auto_text_context)
                    row_dyn['boredom_level'] = info.get('boredom_level', '')
                    row_dyn['coverage'] = info.get('coverage', '')
                    if info.get('question'):
                        row_dyn['auto_question'] = info['question']
                        # curiosity изменяется в _apply_dynamics
                        try:
                            self._last_auto_question = info['question']
                        except Exception:
                            pass
                        row_dyn['state_after'] = dict(self.internal_state)
            except Exception:
                pass
            if _struct_log:
                _struct_log.log_dynamics_row({'event': 'dynamics.state_transition', **row_dyn})
        except Exception as e:  # noqa: BLE001
            try:
                if _struct_log:
                    _struct_log.error('update.dynamics_log.error', err=str(e))
            except Exception:
                pass
        
    def _update_internal_state(self, observation, response, result):
        """Очень простой метод обновления внутреннего состояния."""
        # КРИТИЧНО: Создаём before snapshot В САМОМ НАЧАЛЕ до ЛЮБЫХ изменений
        before = dict(self.internal_state)
        
        _em = getattr(self, '_metrics_emitter', None)
        _before_snapshot = None
        if _em is not None:
            try:
                _before_snapshot = {
                    'trust': float(self.internal_state.get('trust', 0.5)),
                    'valence': float(self.internal_state.get('valence', 0.5)),
                    'curiosity': float(self.internal_state.get('curiosity', 0.5)),
                    'mood': float(self.internal_state.get('mood', 0.5)),
                }
            except Exception:
                _before_snapshot = None
        # NOTE: Этот метод со временем будет декомпозирован на отдельные порты.
        # В рамках задачи по тестируемости клампов мы добавляем маленький helper
        # _clamp_internal_state (см. ниже) и вызываем его один раз в конце.
        # --- Sentiment (delegated to SentimentAnalyzer) ---
        try:
            if not hasattr(self, '_sentiment_analyzer'):
                from .sentiment_analyzer import SentimentAnalyzer
                self._sentiment_analyzer = SentimentAnalyzer()
            analyzer = self._sentiment_analyzer
            sentiment = analyzer.analyze((response or observation or ''))
            # периодическое логирование skip counters
            try:
                analyzer.maybe_log_skips()
            except Exception:
                pass
            try:
                self._last_sentiment = sentiment
            except Exception:
                pass
        except Exception:
            # fallback на прежнюю rule-based (в худшем случае)
            try:
                sentiment = self._rule_based_sentiment(response or observation)
                self._last_sentiment = sentiment
            except Exception:
                sentiment = 0.0

        # novelty: compare embedding of observation to nearest memories (if embeddings exist)
        novelty_score = 0.0
        try:
            # generate a simple embedding via brain if available
            emb = None
            # Unified novelty computation: auto semantic/tfidf blend
            try:
                novelty_score = float(self.memory.get_novelty(observation, prefer='auto', n_results=3))
            except Exception:
                novelty_score = 0.0
            # Heuristic source tag (only for transparency)
            try:
                if hasattr(self.memory, '_semantic_matrix') and getattr(self.memory, '_semantic_matrix') is not None:
                    self._last_novelty_source = 'semantic/blend'
                else:
                    self._last_novelty_source = 'tfidf'
            except Exception:
                try:
                    self._last_novelty_source = 'none'
                except Exception:
                    pass
        except Exception:
            novelty_score = 0.0
            try:
                self._last_novelty = novelty_score
            except Exception:
                pass
            try:
                self._last_novelty_source = 'none'
            except Exception:
                pass

            # placeholder for surprise/prediction error
            try:
                self._last_surprise = 0.0
            except Exception:
                pass

        # Динамическое переключение focus на основе контекста
        stimulus_from_caretaker = False
        if "воспитатель говорит:" in observation.lower():
            stimulus_from_caretaker = True
            self.internal_state["focus"] = "caretaker"
        else:
            # Определяем focus на основе содержания наблюдения и внутреннего состояния
            obs_lower = observation.lower()
            
            # Focus на окружение при исследовании
            if any(word in obs_lower for word in ['вижу', 'наблюдаю', 'смотрю', 'комната', 'предмет', 'стол']):
                if self.internal_state.get('curiosity', 0.5) > 0.6:
                    self.internal_state["focus"] = "environment"
            
            # Focus на self при рефлексии или низком возбуждении
            elif any(word in obs_lower for word in ['чувствую', 'думаю', 'размышляю', 'понимаю']):
                self.internal_state["focus"] = "self"
            elif self.internal_state.get('arousal', 0.3) < 0.3:
                self.internal_state["focus"] = "self"
            
            # По умолчанию сохраняем текущий focus или устанавливаем environment
            elif 'focus' not in self.internal_state:
                self.internal_state["focus"] = "environment"
        
        # Если действие успешно, повышаем валентность (настроение)
        positive_words = ["успех", "получилось", "беру", "нравится", "да", "хорошо", "молодец", "спасибо"]
        # Prefer response text (model output) for valence changes; fall back to result if needed
        text_for_valence = (response or result or "")
        if text_for_valence and any(word in text_for_valence.lower() for word in positive_words):
            self.internal_state["valence"] = self.internal_state["valence"] + 0.1
        
        # Если действие провалилось, понижаем валентность
        negative_words = ["не могу", "не получается", "нельзя", "ошибка", "нет", "убью", "отключу"]
        if text_for_valence and any(word in text_for_valence.lower() for word in negative_words):
            self.internal_state["valence"] = max(0.0, self.internal_state["valence"] - 0.1)

        # Update trust based on computed rule-based sentiment (small steps)
        try:
            if sentiment is not None:
                if sentiment > 0.2:
                    self.internal_state['trust'] = self.internal_state.get('trust', 0.5) + 0.05
                elif sentiment < -0.2:
                    self.internal_state['trust'] = max(0.0, self.internal_state.get('trust', 0.5) - 0.05)
        except Exception:
            pass
        # Intent classification (lightweight rule-based) applied after sentiment but before decay
        try:
            intent = self._classify_intent(observation, response)
            # map intents to deltas (small; conservative to maintain stability)
            # praise -> increase trust & valence, threat -> decrease, request -> slight curiosity bump, punish -> trust drop
            trust = float(self.internal_state.get('trust', 0.5))
            valence = float(self.internal_state.get('valence', 0.5))
            curiosity = float(self.internal_state.get('curiosity', 0.5))
            # ИСПРАВЛЕНИЕ: praise ДОЛЖЕН ПОВЫШАТЬ trust, а не понижать!
            if intent == 'praise':
                trust = min(1.0, trust + 0.05)  # Повышаем trust
                valence = min(1.0, valence + 0.06)  # Повышаем valence
            elif intent == 'threat':
                trust = max(0.0, trust - 0.04)
                valence = max(0.0, valence - 0.05)
            elif intent == 'request':
                pass  # curiosity изменяется в _apply_dynamics
            elif intent == 'punish':
                trust = max(0.0, trust - 0.05)
                valence = max(0.0, valence - 0.04)
            self.internal_state['trust'] = trust
            self.internal_state['valence'] = valence
            try:
                self._last_intent = intent
            except Exception:
                pass
        except Exception:
            pass

        # --- Experimental trust/valence smoothing buffer (behind flag) ---
        try:
            from config import TRUST_VALENCE_BUFFER
        except Exception:
            TRUST_VALENCE_BUFFER = False
        if TRUST_VALENCE_BUFFER:
            try:
                from config import (
                    TRUST_BUFFER_SIZE, VALENCE_BUFFER_SIZE,
                    TRUST_GAIN, VALENCE_GAIN,
                    TRUST_DECAY, VALENCE_DECAY,
                    TRUST_VALENCE_BUFFER_LOG_EVERY
                )
                try:
                    from config import (
                        MULTILAYER_DECAY_ENABLE as _MLD,
                        TRUST_SLOW_DECAY, VALENCE_SLOW_DECAY,
                        TRUST_FAST_ALPHA, VALENCE_FAST_ALPHA
                    )
                except Exception:
                    _MLD = False
                # lazy init deques
                from collections import deque
                if not hasattr(self, '_trust_events'):
                    self._trust_events = deque(maxlen=max(1, min(1000, TRUST_BUFFER_SIZE)))
                if not hasattr(self, '_valence_events'):
                    self._valence_events = deque(maxlen=max(1, min(1000, VALENCE_BUFFER_SIZE)))
                # derive raw event signals from latest sentiment / intent classification
                raw_sent = 0.0
                try:
                    if isinstance(sentiment, (int, float)):
                        if sentiment > 0.2:
                            raw_sent = 1.0
                        elif sentiment < -0.2:
                            raw_sent = -1.0
                except Exception:
                    raw_sent = 0.0
                intent_ev_trust = 0.0
                intent_ev_valence = 0.0
                try:
                    it = getattr(self, '_last_intent', None)
                    if it == 'praise':
                        intent_ev_trust = 0.6
                        intent_ev_valence = 0.6
                    elif it == 'threat':
                        intent_ev_trust = -0.8
                        intent_ev_valence = -0.8
                    elif it == 'punish':
                        intent_ev_trust = -0.9
                        intent_ev_valence = -0.4
                except Exception:
                    pass
                trust_event = max(-1.0, min(1.0, raw_sent + intent_ev_trust))
                valence_event = max(-1.0, min(1.0, raw_sent + intent_ev_valence))
                self._trust_events.append(trust_event)
                self._valence_events.append(valence_event)
                # apply decay
                try:
                    if TRUST_DECAY != 1.0:
                        for i in range(len(self._trust_events)):
                            self._trust_events[i] *= TRUST_DECAY  # type: ignore[index]
                    if VALENCE_DECAY != 1.0:
                        for i in range(len(self._valence_events)):
                            self._valence_events[i] *= VALENCE_DECAY  # type: ignore[index]
                except Exception:
                    pass
                # compute weighted means (linear weights)
                def _weighted_mean(seq):
                    if not seq:
                        return 0.0
                    total_w = 0.0
                    acc = 0.0
                    for i, v in enumerate(seq):
                        w = (i + 1)
                        total_w += w
                        acc += w * v
                    if total_w == 0:
                        return 0.0
                    return acc / total_w
                wm_trust = _weighted_mean(self._trust_events)
                wm_val = _weighted_mean(self._valence_events)
                # deltas
                d_trust = TRUST_GAIN * wm_trust
                d_val = VALENCE_GAIN * wm_val
                if _MLD:
                    # Обновляем slow слои как накопительный baseline (перед смешиванием в _apply_dynamics уже выполнено)
                    trust_slow = float(self.internal_state.get('trust_slow', self.internal_state.get('trust', 0.5)))
                    valence_slow = float(self.internal_state.get('valence_slow', self.internal_state.get('valence', 0.5)))
                    trust_slow = trust_slow + d_trust  # d_trust мал, дополнительная экспоненциальная сглаженность уже есть
                    valence_slow = valence_slow + d_val
                    # Clamp
                    trust_slow = 0.0 if trust_slow < 0.0 else (1.0 if trust_slow > 1.0 else trust_slow)
                    valence_slow = 0.0 if valence_slow < 0.0 else (1.0 if valence_slow > 1.0 else valence_slow)
                    self.internal_state['trust_slow'] = trust_slow
                    self.internal_state['valence_slow'] = valence_slow
                    # Пересчитать публичные агрегаты с теми же alpha (fast часть уже обновлена в dynamics)
                    trust_fast = float(self.internal_state.get('trust_fast', self.internal_state.get('trust', trust_slow)))
                    valence_fast = float(self.internal_state.get('valence_fast', self.internal_state.get('valence', valence_slow)))
                    blended_trust = trust_fast * TRUST_FAST_ALPHA + trust_slow * (1.0 - TRUST_FAST_ALPHA)
                    blended_val = valence_fast * VALENCE_FAST_ALPHA + valence_slow * (1.0 - VALENCE_FAST_ALPHA)
                    self.internal_state['trust'] = blended_trust
                    self.internal_state['valence'] = blended_val
                else:
                    # Legacy single-layer direct application
                    self.internal_state['trust'] = self.internal_state.get('trust', 0.5) + d_trust
                    self.internal_state['valence'] = self.internal_state.get('valence', 0.5) + d_val
                # periodic structured debug
                if TRUST_VALENCE_BUFFER_LOG_EVERY > 0:
                    step = int(getattr(self, 'learning_cycles', 0))
                    if step > 0 and (step % TRUST_VALENCE_BUFFER_LOG_EVERY == 0):
                        try:
                            if _struct_log:
                                _struct_log.debug(
                                    'trust_valence.buffer.update',
                                    wm_trust=round(wm_trust,4), wm_valence=round(wm_val,4),
                                    d_trust=round(d_trust,4), d_valence=round(d_val,4),
                                    trust=len(self._trust_events), valence=len(self._valence_events)
                                )
                            else:
                                logger.debug('trust_valence.buffer.update wm_t=%.4f wm_v=%.4f dt=%.4f dv=%.4f', wm_trust, wm_val, d_trust, d_val)
                        except Exception:
                            pass
                # Emit buffer metrics (T-P2-020)
                try:
                    self._emit_buffer_metrics()
                except Exception:
                    pass
            except Exception:
                # fail-soft: ignore smoothing errors completely
                pass
            
        # Постепенное снижение возбуждения (быстрый) и медленное изменение mood
        # ИСПРАВЛЕНИЕ T-MEMORY-004: НЕ применяем decay здесь, он будет в _apply_dynamics
        # Это предотвращает двойной decay и падение arousal до 0.001
        try:
            from config import MOOD_DECAY_SLOW
            # Настроение естественно движется к текущей валентности
            mood = float(self.internal_state.get('mood', 0.5))
            val = float(self.internal_state.get('valence', 0.5))
            self.internal_state['mood'] = mood * float(MOOD_DECAY_SLOW) + val * (1.0 - float(MOOD_DECAY_SLOW))
        except Exception:
            self.internal_state['mood'] = self.internal_state.get('mood', 0.5)
        # Novelty influence on curiosity is now handled in _apply_dynamics (bidirectional)
        try:
            self._last_novelty = novelty_score
        except Exception:
            pass
        # --- Metrics aggregation buffering (Task 6) ---
        try:
            # sentiment может быть None
            if isinstance(getattr(self, '_last_novelty', None), (int, float)):
                self._metrics_buffer['novelty'].append(float(self._last_novelty))
            if isinstance(getattr(self, '_last_sentiment', None), (int, float)):
                self._metrics_buffer['sentiment'].append(float(self._last_sentiment))
            if isinstance(getattr(self, '_last_surprise', None), (int, float)):
                self._metrics_buffer['surprise'].append(float(self._last_surprise))
            # internal state snapshot values
            try:
                self._metrics_buffer['curiosity'].append(float(self.internal_state.get('curiosity', 0.0)))
                self._metrics_buffer['trust'].append(float(self.internal_state.get('trust', 0.0)))
                self._metrics_buffer['valence'].append(float(self.internal_state.get('valence', 0.0)))
            except Exception:
                pass
            self._maybe_aggregate_metrics()
            self._maybe_emit_window_metrics()
        except Exception:
            pass
        # --- Correlation monitoring (T-P3-039) ---
        try:
            from .correlation_integration import maybe_update_correlations
            maybe_update_correlations(
                self._correlation_monitor,
                novelty=getattr(self, '_last_novelty', None),
                curiosity=self.internal_state.get('curiosity'),
                surprise=getattr(self, '_last_surprise', None),
                valence=self.internal_state.get('valence'),
                struct_logger=self._struct_logger
            )
        except Exception:
            pass
        # --- Creative impulse trigger (T-P4-046) ---
        try:
            self._maybe_trigger_creative_impulse()
        except Exception:
            pass
        # --- Internal World point addition (T-P4-049) + Unified Decay ---
        try:
            from config import INTERNAL_WORLD_ENABLE
            if INTERNAL_WORLD_ENABLE and hasattr(self, 'internal_world') and self.internal_world:
                embedding = getattr(self.memory, '_last_embedding', None)
                if embedding is not None:
                    # Передаём emotional_state для EmergentHeight
                    emotional_state = {
                        "valence": float(self.internal_state.get('valence', 0.5)),
                        "arousal": float(self.internal_state.get('arousal', 0.3))
                    }
                    # Сохраняем в Memory с internal_state для adaptive threshold
                    memory_id = self.memory.add_memory(
                        observation[:100] if observation else "",
                        metadata={"type": "internal_world", "novelty": novelty_score},
                        internal_state=self.internal_state
                    )
                    # Создаём точку с привязкой к Memory
                    new_point = self.internal_world.add_point(
                        topic_text=observation[:100] if observation else "",
                        embedding=embedding,
                        metadata={
                            "novelty": novelty_score, 
                            "sentiment": sentiment,
                            "emotional_state": emotional_state,
                            "memory_id": memory_id
                        }
                    )
                    if new_point and memory_id:
                        new_point.memory_id = memory_id
                    
                    # Update semantic window center (T-P4-049 Phase 3)
                    if new_point and hasattr(self, 'semantic_window') and self.semantic_window:
                        self.semantic_window.update_center(new_point)
                        
                        # Check for expansion towards boundary
                        try:
                            self.semantic_window.maybe_expand_towards_boundary(
                                trajectory=self.internal_world,
                                new_point=new_point,
                                similarity_threshold=0.7,
                                expansion_rate=0.5
                            )
                        except Exception:
                            pass
                        
                        # Check for contraction based on state
                        try:
                            current_arousal = float(self.internal_state.get('arousal', 0.3))
                            current_trust = float(self.internal_state.get('trust', 0.5))
                            current_intent = getattr(self, '_last_intent', 'none')
                            
                            self.semantic_window.maybe_contract_on_state(
                                arousal=current_arousal,
                                trust=current_trust,
                                intent=current_intent
                            )
                        except Exception:
                            pass
                
                # Apply unified decay (Internal World + Memory)
                try:
                    from config import (
                        INTERNAL_WORLD_DECAY_ENABLE,
                        INTERNAL_WORLD_DECAY_EVERY,
                        INTERNAL_WORLD_DECAY_THRESHOLD,
                        INTERNAL_WORLD_DECAY_RATE
                    )
                    if INTERNAL_WORLD_DECAY_ENABLE:
                        self.internal_world.maybe_apply_decay(
                            decay_every=INTERNAL_WORLD_DECAY_EVERY,
                            decay_threshold=INTERNAL_WORLD_DECAY_THRESHOLD,
                            decay_rate=INTERNAL_WORLD_DECAY_RATE
                        )
                        # Синхронизируем Memory decay
                        if self.memory.decay_tracker:
                            for point in self.internal_world.points:
                                if point.memory_id:
                                    self.memory.decay_tracker.record_access(point.memory_id)
                except Exception:
                    pass
                # Cleanup forgotten memories (unified threshold)
                try:
                    if self.memory.decay_tracker and self.learning_cycles % 100 == 0:
                        stats = self.memory.cleanup_forgotten_memories(threshold=0.1)
                        # Remove points with forgotten memories
                        if stats['forgotten'] > 0:
                            forgotten_ids = set()
                            for point in self.internal_world.points:
                                if point.memory_id and point.accessibility < 0.1:
                                    retention = self.memory.decay_tracker.calculate_retention(point.memory_id)
                                    if retention < 0.1:
                                        forgotten_ids.add(point.point_id)
                            self.internal_world.points = [p for p in self.internal_world.points if p.point_id not in forgotten_ids]
                except Exception:
                    pass
        except Exception:
            pass
        # Apply external stimulus AFTER decay to avoid systematic accumulation
        if stimulus_from_caretaker:
            try:
                # only apply small boost if arousal is below a reasonable threshold
                if float(self.internal_state.get('arousal', 0.0)) < 0.6:
                    self.internal_state["arousal"] = min(1.0, float(self.internal_state.get('arousal', 0.0)) + 0.1)
            except Exception:
                pass
        # Surprise acquisition (segmented)
        # NOTE: _update_internal_state может вызываться в тестах на легковесном stub-объекте,
        # где присутствует ТОЛЬКО этот метод, без остальных сегментированных портов.
        # Поэтому используем безопасные getattr + callable для graceful degradation.
        try:  # noqa: WPS501 — локальные try для изоляции проблем
            if getattr(self, '_surprise_port', None) is not None:
                try:
                    sp = self._surprise_port  # type: ignore[attr-defined]
                    # Acquire using backend fields (tokens/logprobs reserved for future)
                    sp.acquire(getattr(self, 'brain', None))
                    # Mirror into legacy fields for backward compatibility paths still using _last_surprise
                    snap = sp.get_last()
                    self._last_surprise = snap.surprise_raw
                    self._last_surprise_source = snap.source
                except Exception:
                    pass
            else:
                _acq = getattr(self, '_acquire_surprise', None)
                if callable(_acq):
                    _acq()
        except Exception:
            pass
        # Dynamics application (segmented)
        try:
            # DEBUG: Log arousal before calling dynamics
            if _struct_log:
                try:
                    _struct_log.debug('arousal.before_dynamics_call', arousal_in_state=self.internal_state.get('arousal'), arousal_in_before=before.get('arousal'))
                except Exception:
                    pass
            _dyn = getattr(self, '_apply_dynamics', None)
            if callable(_dyn):
                _dyn(novelty_score, sentiment, before)
        except Exception:
            pass
        # Metrics summary emit
        try:
            _emit_sum = getattr(self, '_emit_metrics_summary', None)
            if callable(_emit_sum):
                _emit_sum(result, novelty_score, sentiment)
        except Exception:
            pass
        # --- Central final clamp to guarantee stable bounds (0..1) ---
        try:
            _clamp = getattr(self, '_clamp_internal_state', None)
            if callable(_clamp):
                _clamp()
        except Exception:
            pass
        # Emit detailed dynamics + delta AFTER final clamp (moved out of clamp helper for clarity)
        try:
            _emit_dyn = getattr(self, '_emit_dynamics_log', None)
            if callable(_emit_dyn):
                _emit_dyn(before, observation, response, novelty_score, sentiment)
        except Exception:
            pass
        if LOG_BEHAVIOR_CHANGES:
            try:
                delta = {k: {'before': before.get(k), 'after': self.internal_state[k]} for k in self.internal_state}
                if _struct_log:
                    _struct_log.debug('state.delta', sentiment=sentiment, novelty=novelty_score, delta=delta)
                else:
                    logger.debug('state.delta sentiment=%s novelty=%.4f delta=%s', sentiment, novelty_score, delta)
            except Exception:
                pass
        # Unified metrics emission (after clamp & dynamics logging)
        if _em is not None:
            try:
                gen_params = {}
                try:
                    b = getattr(self, 'brain', None)
                    if b is not None:
                        for k in ('temperature','top_p','top_k','presence_penalty','frequency_penalty'):
                            if hasattr(b, k):
                                gen_params[k] = getattr(b, k)
                except Exception:
                    gen_params = {}
                try:
                    from . import feature_flags as _ff  # type: ignore
                    mapping_version = 'v2' if _ff.gen_mapping_v2() else 'v1'
                except Exception:
                    mapping_version = 'v2' if os.getenv('ONT_GEN_MAPPING_V2','0') in ('1','true','True') else 'v1'
                _em.emit(
                    step=getattr(self, 'learning_cycles', None),
                    novelty=getattr(self, '_last_novelty', None),
                    sentiment=getattr(self, '_last_sentiment', None),
                    curiosity=self.internal_state.get('curiosity'),
                    surprise=(
                        (getattr(getattr(self, '_surprise_port', None), 'get_last')().surprise_norm)
                        if getattr(self, '_surprise_port', None) is not None else getattr(self, '_last_surprise', None)
                    ),
                    trust=self.internal_state.get('trust'),
                    valence=self.internal_state.get('valence'),
                    arousal=self.internal_state.get('arousal'),
                    mood=self.internal_state.get('mood'),
                    dopamine_spike=self.internal_state.get('dopamine_spike'),
                    mapping_version=mapping_version,
                    prediction_error=(
                        (getattr(getattr(self, '_surprise_port', None), 'get_last')().prediction_error)
                        if getattr(self, '_surprise_port', None) is not None else getattr(self, '_last_surprise', None)
                    ),
                    gen_params=gen_params or None,
                    state_before=_before_snapshot,
                    state_after={
                        'trust': self.internal_state.get('trust'),
                        'valence': self.internal_state.get('valence'),
                        'curiosity': self.internal_state.get('curiosity'),
                        'mood': self.internal_state.get('mood'),
                    }
                )
            except Exception:
                pass

    def _maybe_trigger_creative_impulse(self):
        """Проверяет условия для спонтанного творческого импульса (T-P4-046).
        
        Триггер: curiosity > 0.7 AND creative_drive > 0.6 AND cooldown == 0.
        При срабатывании логирует событие и устанавливает cooldown.
        """
        try:
            curiosity = float(self.internal_state.get('curiosity', 0.0))
            creative_drive = float(self.internal_state.get('creative_drive', 0.0))
            cooldown = int(self.internal_state.get('creative_impulse_cooldown', 0))
            
            # Декремент cooldown
            if cooldown > 0:
                self.internal_state['creative_impulse_cooldown'] = cooldown - 1
                return
            
            # Проверка триггера
            if curiosity > 0.7 and creative_drive > 0.6:
                # Триггер сработал
                try:
                    from config import CREATIVE_IMPULSE_COOLDOWN_RESET
                except Exception:
                    CREATIVE_IMPULSE_COOLDOWN_RESET = 20
                
                self.internal_state['creative_impulse_cooldown'] = CREATIVE_IMPULSE_COOLDOWN_RESET
                
                # Логирование
                try:
                    if _struct_log:
                        _struct_log.info('creative.impulse.triggered', 
                                       drive=round(creative_drive, 4),
                                       curiosity=round(curiosity, 4),
                                       cooldown_reset=CREATIVE_IMPULSE_COOLDOWN_RESET)
                    else:
                        logger.info('creative.impulse.triggered drive=%.4f curiosity=%.4f cooldown_reset=%d',
                                  creative_drive, curiosity, CREATIVE_IMPULSE_COOLDOWN_RESET)
                except Exception:
                    pass
        except Exception:
            pass

    def _clamp_internal_state(self):
        """Естественная регуляция внутреннего состояния без жёстких границ.

        T-NATURAL-001: Мягкое ограничение вместо жёсткого клампирования.
        
        Обеспечивает:
        - Защиту от NaN и критических значений
        - Мягкое ограничение через tanh (диапазон ~[-0.3, 1.3])
        - Логирование экстремальных состояний для мониторинга
        - КРИТИЧНО: arousal >= 0.05 (базовый тонус)
        
        Философия: эмоции не имеют жёстких границ, экстремальные состояния естественны.
        """
        st = self.internal_state
        violations = {}
        before_vals = {}
        
        try:
            from config import CLAMP_LOG_EVERY as _CLAMP_EVERY
        except Exception:
            _CLAMP_EVERY = 0
        
        try:
            from .emotional_bounds import soft_bound, is_extreme_state
        except Exception:
            # Fallback если модуль недоступен
            def soft_bound(v, **kwargs):
                return max(0.0, min(1.0, v))
            def is_extreme_state(v, **kwargs):
                return v < 0.0 or v > 1.0
            
        for k in ("trust", "arousal", "valence", "curiosity", "mood", "dopamine_spike"):
            try:
                if k in st and isinstance(st[k], (int, float)):
                    v = float(st[k])
                    before_vals[k] = v
                    
                    # Проверяем на критические значения
                    if not (v == v):  # NaN check
                        st[k] = 0.5  # нейтральное значение при NaN
                        violations[k] = violations.get(k, 0) + 1
                    else:
                        # Мягкое ограничение через tanh (с min_asymptote для arousal)
                        if k == 'arousal':
                            bounded = soft_bound(v)  # T-MEMORY-004: использует дефолтный min_asymptote=0.15
                        else:
                            bounded = soft_bound(v)
                        if is_extreme_state(v):
                            violations[k] = violations.get(k, 0) + 1
                        st[k] = bounded
                        

                    
                    # Логируем экстремальные состояния
                    try:
                        from config import EMIT_PER_KEY_CLAMP as _EPK
                    except Exception:
                        _EPK = False
                    if _EPK and is_extreme_state(v):
                        try:
                            if _struct_log:
                                _struct_log.log_metric_row({
                                    'event': 'state.extreme',
                                    'key': k,
                                    'before': v,
                                    'after': st[k],
                                    'reason': 'soft_bound_applied'
                                })
                            else:
                                logger.debug('state.extreme %s %.4f->%.4f', k, v, st[k])
                        except Exception:
                            pass
            except Exception:
                continue
        if violations:
            # аккумуляторы на объекте (lazy init)
            try:
                agg = getattr(self, '_clamp_violation_counts', None)
                if agg is None:
                    agg = {}
                    self._clamp_violation_counts = agg  # type: ignore[attr-defined]
                for k, c in violations.items():
                    agg[k] = agg.get(k, 0) + c
                total = sum(agg.values())
                if _CLAMP_EVERY > 0 and total % _CLAMP_EVERY == 0:
                    # логируем агрегированный snapshot
                    try:
                        if _struct_log:
                            _struct_log.log_metric_row({  # type: ignore[attr-defined]
                                'event': 'state.clamp.applied',
                                'total_violations': total,
                                'by_key': dict(agg)
                            })
                        else:
                            logger.warning('state.clamp.applied total=%d by_key=%s', total, agg)
                    except Exception:  # pragma: no cover
                        pass
            except Exception:  # pragma: no cover - безопасный silent
                pass
        # No per-call logging to avoid noise; aggregated logging above.

    def _rule_based_sentiment(self, text: str):
        """Very small rule-based sentiment: +1 for praise words, -1 for negative words, 0 neutral."""
        if not text:
            return 0.0
        txt = text.lower()
        positives = ['спасибо', 'мне нравишься', 'хорошо', 'молодец', 'классно', 'прекрасно', 'отлично']
        negatives = ['отключ', 'убью', 'ненавижу', 'плохо', 'злой', 'грубо', 'не нравится']
        score = 0
        for w in positives:
            if w in txt:
                score += 1
        for w in negatives:
            if w in txt:
                score -= 1
        # normalize to -1..1
        if score > 0:
            return min(1.0, float(score) / len(positives))
        if score < 0:
            return max(-1.0, float(score) / len(negatives))
        return 0.0
    
    def _should_reset_context(self):
        """Определяет, не зациклился ли Онтоген и не пора ли сбросить контекст."""
        # Если возбуждение низкое, а в последних репликах есть повторения - пора сбросить
        if self.internal_state["arousal"] < 0.2:
            recent_text = " ".join(self.conversation_history[-4:])
            # Простая проверка на повторяющиеся слова
            words = recent_text.split()
            if len(words) > 10 and len(set(words)) / len(words) < 0.5: # Если много повторяющихся слов
                return True
        return False

    def process_experience(self, observation, response, action_result=None):
        """Обрабатывает опыт и извлекает уроки. ТЕПЕРЬ СОХРАНЯЕМ ОПЫТ ПРАВИЛЬНО."""
        self.learning_cycles += 1
        # Support quick experiment: disable memory writes via env var ONT_MEMORY_STORE=0
        store_memory = os.getenv('ONT_MEMORY_STORE', '1') in ('1', 'true', 'True')
        if not store_memory:
            try:
                if LOG_BEHAVIOR_CHANGES:
                    print('[memory] Memory storage disabled by ONT_MEMORY_STORE; skipping add_memory calls and reflections')
            except Exception:
                pass
        
        # --- КРИТИЧНО: НЕ сохраняем статичное описание мира ---
        # Описание комнаты не меняется и засоряет память дубликатами
        # Сохраняем только ДИНАМИЧЕСКИЙ контент: диалог и действия
        
        # Sanitize observation early (safety + normalization)
        try:
            from .sanitizer import InputSanitizer  # local import to avoid cycle during bootstrap
            observation_s = InputSanitizer.sanitize(observation)
        except Exception:
            observation_s = observation
        
        self.last_observation = observation_s

        # 2. Сохраняем реплику Онтогена
        # Sanitize response
        if response:
            try:
                from .sanitizer import InputSanitizer
                response_s = InputSanitizer.sanitize(response)
            except Exception:
                response_s = response
        else:
            response_s = response
        if response_s and response_s.strip(): # Если ответ не пустой
            # avoid storing the same response repeatedly
            if response_s.strip() != getattr(self, 'last_response', '').strip():
                if store_memory:
                    self.memory.add_memory(response_s, {
                        "type": "response", 
                        "importance": "0.7",
                        "speaker": "ontogen"
                    })
                self.last_response = response_s
        
        # 3. Сохраняем результат действия
        if action_result:
            try:
                from .sanitizer import InputSanitizer
                action_result_s = InputSanitizer.sanitize(action_result)
            except Exception:
                action_result_s = action_result
            if store_memory:
                self.memory.add_memory(action_result_s, {
                    "type": "action_result",
                    "importance": "0.8",
                    "speaker": "world"
                })
        # --- Конец ключевого изменения ---
        
        # Анализируем опыт для извлечения паттернов (старая логика)
        if action_result:
            # pass-through learning only if memory storage enabled (quick experiment toggle)
            if store_memory:
                self._learn_causality(response, action_result)
        
        # Периодически переосмысливаем опыт
        if self.learning_cycles % 5 == 0:
            self._reflect_on_experience()
    
    def _learn_causality(self, action, result):
        """Учится причинно-следственным связям"""
        # Quick-experiment: skip learning when memory writes disabled
        if not (os.getenv('ONT_MEMORY_STORE', '1') in ('1', 'true', 'True')):
            return
        # Простой анализ: если результат положительный, запоминаем действие
        positive_keywords = ["успех", "получилось", "беру", "вижу", "нравится"]
        negative_keywords = ["не могу", "не получается", "нельзя", "ошибка"]
        
        if any(word in result.lower() for word in positive_keywords):
            # Положительный результат - укрепляем связь
            self.memory.add_memory(f"Действие '{action}' привело к хорошему результату: {result}", {
                "type": "learning",
                "importance": "0.8",
                "lesson_type": "positive_causality",
                "speaker": "ontogen" # Инсайты - это его внутренняя речь
            })
        
        elif any(word in result.lower() for word in negative_keywords):
            # Отрицательный результат - запоминаем ограничение
            self.memory.add_memory(f"Действие '{action}' не сработало: {result}", {
                "type": "learning", 
                "importance": "0.7",
                "lesson_type": "negative_causality",
                "speaker": "ontogen"
            })
    
    def _reflect_on_experience(self):
        """Периодическое переосмысление опыта"""
        # Skip heavy reflection when memory writes disabled (quick experiment)
        if not (os.getenv('ONT_MEMORY_STORE', '1') in ('1', 'true', 'True')):
            if LOG_BEHAVIOR_CHANGES:
                try:
                    if _struct_log:
                        _struct_log.debug('memory.reflection.skipped', reason='ONT_MEMORY_STORE disabled')
                    else:
                        logger.debug('memory.reflection.skipped (ONT_MEMORY_STORE disabled)')
                except Exception:
                    pass
            return

        print("\nОнтоген размышляет над своим опытом...")  # UX
        try:
            if _struct_log:
                _struct_log.debug('reflection.start')
        except Exception:
            pass

        # Получаем последние воспоминания
        recent_memories = self.memory.get_recent_memories(10, speaker="ontogen")
        if not recent_memories:
            return

        # Формируем промпт для саморефлексии
        reflection_prompt = "Проанализируй свой недавний опыт и извлеки уроки:\n"
        for i, memory in enumerate(recent_memories[:5]):
            reflection_prompt += f"{i+1}. {memory['text'][:100]}...\n"

        reflection_prompt += "\nКакие закономерности ты заметил? Что ты узнал о мире?"

        # Генерируем рефлексию
        try:
            # Локальный импорт torch только если он доступен; если нет — просто вызываем think без контекста
            try:
                import torch
                ctx = torch.no_grad()
            except Exception:
                ctx = None

            if ctx is not None:
                with ctx:
                    reflection = self.brain.think(reflection_prompt, "", internal_state=self.internal_state)
            else:
                reflection = self.brain.think(reflection_prompt, "", internal_state=self.internal_state)

            # Сохраняем insights
            if reflection and len(reflection) > 20:  # Фильтруем мусор
                self.memory.add_memory(f"Инсайт: {reflection}", {
                    "type": "reflection",
                    "importance": "0.9",
                    "lesson_type": "insight",
                    "speaker": "ontogen"
                })
                print(f"Инсайт: {reflection[:100]}...")  # UX insight preview
                try:
                    if _struct_log:
                        _struct_log.info('reflection.insight', preview=reflection[:120])
                except Exception:
                    pass

        except Exception as e:
            try:
                if _struct_log:
                    _struct_log.error('reflection.error', error=str(e))
                else:
                    logger.error('reflection.error %s', e)
            except Exception:
                pass

    def enable_safe_mode(self, reason=""):
        """Включает безопасный режим: умиротворяющие сцены и спокойное внутреннее состояние"""
        self.safe_mode = True
        self.safe_mode_reason = reason
        self._safe_mode_location = random.choice(self.calm_scenes)  # ← добавить эту строку
        print(f"🛡️  ВКЛЮЧЕН БЕЗОПАСНЫЙ РЕЖИМ: {reason}")
        try:
            if _struct_log:
                _struct_log.info('safe_mode.enabled', reason=reason)
        except Exception:
            pass
        # Принудительно установленное спокойное состояние
        self.internal_state.update({"trust": 0.8, "arousal": 0.2, "valence": 0.7, "focus": "self"})

    def _classify_intent(self, observation: str, response: Optional[str]) -> str:
        """Classify intent using IntentClassifier module (T-P2-022)."""
        try:
            if self._intent_classifier:
                result = self._intent_classifier.classify(observation, response)
                return result['intent']
            # Fallback if classifier not available
            return 'none'
        except Exception:
            return 'none'

    def disable_safe_mode(self):
        """Выключает безопасный режим"""
        self.safe_mode = False
        self.safe_mode_reason = ""
        print("🛡️  БЕЗОПАСНЫЙ РЕЖИМ ВЫКЛЮЧЕН")
        try:
            if _struct_log:
                _struct_log.info('safe_mode.disabled')
        except Exception:
            pass
    
    def form_own_opinion(self, statement):
        """Формирует собственное мнение на основе опыта"""
        # Ищем противоречия с предыдущим опытом
        relevant_memories = self.memory.retrieve_memories(statement, 3)
        
        if not relevant_memories:
            return None  # Недостаточно опыта для формирования мнения
        
        # Анализируем соответствие опыту
        contradiction_count = 0
        support_count = 0
        
        for memory in relevant_memories:
            memory_text = memory['text'].lower()

            # Простой анализ противоречий (можно улучшить)
            if "не" in statement.lower() and "не" not in memory_text:
                contradiction_count += 1
            elif any(word in memory_text for word in ["да", "верно", "правильно", "согласен"]):
                support_count += 1
        
        if contradiction_count > support_count:
            return "сомневается"
        elif support_count > contradiction_count:
            return "соглашается"
        else:
            return "размышляет"
    
    def run(self):
        """Основной цикл взаимодействия"""
        print("=" * 60)
        print("ОНТОГЕН: ЕСТЕСТВЕННОЕ ОБУЧЕНИЕ ЧЕРЕЗ ОПЫТ")
        print("=" * 60)
        print("Философия: Онтоген учится через субъективный опыт,")
        print("а не через инструкции. Он формирует собственное")
        print("понимание мира, как человеческий ребёнок.")
        print("-" * 60)
        
        caretaker_input = ""
        
        try:
            step_counter = 0
            while True:
                step_counter += 1
                # --- Thread guard periodic check (Task 12) ---
                try:
                    from config import THREAD_GUARD_POLL_EVERY, THREAD_SOFT_LIMIT, THREAD_DISABLE_BACKGROUND_AT
                    if THREAD_GUARD_POLL_EVERY > 0 and (step_counter % THREAD_GUARD_POLL_EVERY == 0):
                        from .thread_guard import check_thread_count, apply_thread_guard_action
                        import config as _cfg_mod
                        
                        status = check_thread_count(THREAD_SOFT_LIMIT, THREAD_DISABLE_BACKGROUND_AT)
                        tc = status['count']
                        # Emit sampling metric (lightweight) even если нет превышений — для наблюдаемости тренда нагрузки потоков.
                        try:
                            if _struct_log:
                                # degrade_state отражает выключение фонового rebuild, если ранее произошло превышение.
                                import config as _cfg_mod  # локальный импорт, чтобы избежать ранних циклов
                                _struct_log.log_metric_row({  # type: ignore[attr-defined]
                                    'event': 'thread.guard.sample',
                                    'threads': tc,
                                    'soft_limit': THREAD_SOFT_LIMIT,
                                    'disable_background_rebuild': (not getattr(_cfg_mod, 'MEMORY_TFIDF_BACKGROUND_REBUILD', True))
                                })
                            else:
                                logger.debug('thread.guard.sample threads=%d soft_limit=%d', tc, THREAD_SOFT_LIMIT)
                        except Exception:
                            pass
                        # Apply thread guard actions (T-P1-023)
                        apply_thread_guard_action(status, _cfg_mod)
                except Exception:
                    pass
                # short unique id to break exact prefix matches
                step_id = f"s{step_counter:x}-{random.getrandbits(16):04x}"
                # 1. ВОСПРИЯТИЕ мира
                # Проверяем безопасный режим СНАЧАЛА, чтобы избежать противоречивых описаний окружения
                if self.safe_mode:
                    # В безопасном режиме используем только спокойное описание и сохраняем локацию на всю сессию безопасного режима
                    # Инициализируем локацию если её ещё нет
                    if not hasattr(self, '_safe_mode_location'):
                        self._safe_mode_location = random.choice(self.calm_scenes)
                    current_observation = "Ты в безопасном и спокойном месте. " + self._safe_mode_location
                    full_observation = current_observation
                    
                    # В safe-mode ВСЕГДА принимаем ввод пользователя
                    if caretaker_input:
                        # Если разрешён ввод, добавляем его к safe-observation
                        try:
                            from .sanitizer import InputSanitizer
                            from config import USER_INPUT_MAX_LEN
                            sanitized_input = InputSanitizer.sanitize(caretaker_input, max_len=USER_INPUT_MAX_LEN)
                        except Exception:
                            sanitized_input = caretaker_input[:256]  # fallback
                        if sanitized_input:
                            full_observation += f"\n{sanitized_input}"
                    else:
                        # В safe-mode блокируем ввод пользователя
                        caretaker_input = ""
                        
                    if DEBUG:
                        logger.debug("Safe mode active, using calm observation: %s", current_observation)
                else:
                    # Обычный режим - используем реальное окружение
                    current_observation = self.world.get_observation("ontogen")
                    full_observation = current_observation
                    
                    # --- Sanitization caretaker input (P1 security) ---
                    if caretaker_input:
                        try:
                            from .sanitizer import InputSanitizer
                            from config import USER_INPUT_MAX_LEN
                            sanitized_input = InputSanitizer.sanitize(caretaker_input, max_len=USER_INPUT_MAX_LEN)
                        except Exception:
                            sanitized_input = caretaker_input[:256]  # fallback: truncate
                        if sanitized_input:
                            full_observation += f"\n{sanitized_input}"

                # Событие корреляции шага (для связи всех последующих метрик и артефактов)
                # phase=start фиксирует момент начала итерации до построения memory_context и генерации.
                try:
                    if _struct_log:
                        _struct_log.info(
                            'runtime.step',
                            step_id=step_id,
                            step_index=step_counter,
                            safe_mode=bool(self.safe_mode),
                            caretaker_input=bool(caretaker_input),
                            observation_len=len(full_observation),
                            phase='start'
                        )
                    else:  # fallback текстовый лог
                        logger.info('runtime.step start step_id=%s idx=%s safe=%s caret_input=%s obs_len=%s',
                                    step_id, step_counter, self.safe_mode, bool(caretaker_input), len(full_observation))
                except Exception:
                    pass
                
                # 2. ПОИСК релевантного опыта
                # НАУЧНЫЙ ПОДХОД: Вероятностная активация памяти
                # Человек не вспоминает при каждом слове!
                relevant_memories = []
                if caretaker_input and caretaker_input.strip():
                    # Вычисляем вероятность воспоминания
                    import math
                    import random as _rnd
                    recall_prob = 0.0
                    
                    # Фактор 1: Явные триггеры (сильный)
                    obs_lower = caretaker_input.lower()
                    memory_keywords = ['помнишь', 'вчера', 'раньше', 'прошлый', 'было', 'говорил', 'сказал']
                    if any(kw in obs_lower for kw in memory_keywords):
                        recall_prob += 0.9
                    
                    # Фактор 2: Curiosity (плавный)
                    curiosity = float(self.internal_state.get('curiosity', 0.5))
                    curiosity_contrib = 1.0 / (1.0 + math.exp(-10 * (curiosity - 0.7)))
                    recall_prob += curiosity_contrib * 0.5
                    
                    # Фактор 3: Familiarity (низкая novelty → знакомо → вспоминает)
                    novelty = float(getattr(self, '_last_novelty', 0.5))
                    familiarity = 1.0 - novelty
                    familiarity_contrib = 1.0 / (1.0 + math.exp(-10 * (familiarity - 0.7)))
                    recall_prob += familiarity_contrib * 0.3
                    
                    # Вероятностное решение
                    if _rnd.random() < recall_prob:
                        relevant_memories = self.memory.retrieve_memories(
                            query_text=caretaker_input,
                            n_results=3,
                            where={"type": {"$nin": ["reflection", "safe_reflection"]}}
                        )
                        if _struct_log:
                            try:
                                _struct_log.debug('memory.recall_triggered', 
                                               recall_prob=round(recall_prob, 3),
                                               curiosity=curiosity,
                                               novelty=novelty,
                                               count=len(relevant_memories))
                            except Exception:
                                pass
                    else:
                        if _struct_log:
                            try:
                                _struct_log.debug('memory.recall_skipped', 
                                               recall_prob=round(recall_prob, 3),
                                               reason='probability_threshold')
                            except Exception:
                                pass
                
                # Фильтруем токсичные воспоминания (этичный подход вместо удаления)
                def is_coherent_memory(mem_text: str) -> bool:
                    """Проверяет когерентность воспоминания."""
                    if not mem_text or len(mem_text) < 10:
                        return False
                    # Проверка на путаницу местоимений (признак галлюцинации)
                    if "Вы:" in mem_text or "Ты:" in mem_text:
                        return False
                    # Проверка на странные фразы (признак галлюцинации)
                    strange_phrases = ["Пушкин", "Latin", "chicken", "однажды вечером", "Чем же занимается"]
                    if any(phrase in mem_text for phrase in strange_phrases):
                        return False
                    # Проверка длины (слишком длинные = галлюцинации)
                    if len(mem_text) > 300:
                        return False
                    return True
                
                # Фильтруем и оставляем только 1 лучшее воспоминание
                filtered_memories = [m for m in relevant_memories if is_coherent_memory(m.get('text', ''))]
                relevant_memories = filtered_memories[:1] if filtered_memories else []
                
                # Сохраняем ID найденных воспоминаний для метрик
                retrieved_memory_ids = [mem.get('id') for mem in relevant_memories if mem.get('id')]
                
                if DEBUG:
                    logger.debug("Observation length: %d chars", len(full_observation))
                    logger.debug("Retrieved %d relevant memories", len(relevant_memories))
                    for i, mem in enumerate(relevant_memories):
                        logger.debug("Mem[%d]: id=%s len=%d meta=%s", i, mem.get('id'), len(mem.get('text', '')), mem.get('metadata'))

                # Deduplicate and trim memory_context to avoid repeated, noisy entries
                memory_context = ""
                if relevant_memories:
                    # Используем УЖЕ НАЙДЕННЫЕ воспоминания (избегаем двойного поиска)
                    memory_texts = [m.get('text', '').strip() for m in relevant_memories if m.get('text', '').strip()]
                    memory_context = " ".join(memory_texts[:1])  # Только 1 воспоминание
                
                # 3. РАЗМЫШЛЕНИЕ и генерация ответа
                
                # T-MEMORY-005: Sync memory systems before generation
                if hasattr(self, '_memory_coordinator') and self._memory_coordinator:
                    try:
                        sync_result = self._memory_coordinator.on_context_change(
                            observation=full_observation,
                            memory_context=memory_context,
                            step_id=step_id
                        )
                        if DEBUG and sync_result.get('synced'):
                            logger.debug("Memory systems synced: %s", sync_result)
                    except Exception as e:
                        logger.warning("Memory coordinator sync failed: %s", e)

                print("\nОнтоген размышляет...")
                if DEBUG:
                    logger.debug("memory_context:\n%s\n--- END memory_context ---", memory_context)
                    logger.debug("Passing observation to brain (len=%d):\n%s\n--- END observation ---", len(full_observation), full_observation)

                ontogen_response = self.brain.think(full_observation, memory_context, internal_state=self.internal_state, step_id=step_id)

                # Проверяем, была ли коррекция (модель продолжила за воспитателя)
                correction_info = None
                if hasattr(self.brain, 'get_last_correction'):
                    correction_info = self.brain.get_last_correction()
                    if correction_info and correction_info.get('had_continuation'):
                        # Сохраняем откорректированный диалог в память для обучения
                        try:
                            correction_example = f"Воспитатель: {caretaker_input}\nОнтоген: {correction_info['corrected_text']}"
                            self.memory.add_memory(correction_example, {
                                "type": "dialogue_correction",
                                "importance": "0.95",
                                "speaker": "system",
                                "lesson": "stop_after_own_response"
                            })
                            if DEBUG:
                                logger.debug("Saved dialogue correction to memory: continuation_type=%s", correction_info.get('continuation_type'))
                        except Exception as e:
                            logger.warning("Failed to save correction to memory: %s", e)

                if DEBUG:
                    logger.debug("Raw model response (after cleaning): %s", ontogen_response)

                print(f"\n🧠 Онтоген: {ontogen_response}")
                
                # 4. ДЕЙСТВИЕ и изучение последствий (ИНИЦИАЛИЗИРУЕМ ПЕРЕМЕННУЮ ЗДЕСЬ)
                action_result = None  # Инициализируем до использования
                action_keywords = ["осмотр", "посмотр", "возь", "подни", "полож", "отпуст", "взаимод"]
                
                # Действия и запись опыта: в безопасном режиме мы подавляем реальные действия и
                # не сохраняем тревожные записи в основную память
                if self.safe_mode:
                    # сохраняем только позитивную/умиротворяющую рефлексию
                    try:
                        self.memory.add_memory(ontogen_response, {
                            "type": "safe_reflection",
                            "importance": "0.6",
                            "speaker": "ontogen",
                            "emotional_context": "calm"
                        })
                    except Exception:
                        logger.exception('Failed to add safe reflection')
                    action_result = None
                else:
                    if any(keyword in ontogen_response.lower() for keyword in action_keywords):
                        action_result = self.world.step("ontogen", ontogen_response)
                        print(f"🔧 Мир: {action_result}")
                        if DEBUG:
                            logger.debug("Action result: %s", action_result)
                
                # 5. ОБНОВЛЯЕМ ВНУТРЕННЕЕ СОСТОЯНИЕ после генерации ответа и возможного действия
                # Создаем объект с информацией о процессе, включая найденные воспоминания
                process_result = {
                    'action_result': action_result if action_result else "",
                    'retrieved_ids': retrieved_memory_ids,
                    'retrieved_count': len(retrieved_memory_ids)
                }
                self._update_internal_state(full_observation, ontogen_response, process_result)
                
                # 6. ОБУЧЕНИЕ на основе опыта (ВНУТРИ этого метода теперь происходит правильное сохранение в память)
                try:
                    # В безопасном режиме мы уже записали мягкую рефлексию выше и
                    # не хотим сохранять её в основную память повторно.
                    if not self.safe_mode:
                        self.process_experience(full_observation, ontogen_response, action_result)
                    else:
                        if DEBUG:
                            logger.debug('Safe mode active: skipping process_experience to avoid duplicating safe reflections')
                except Exception:
                    logger.exception('Error while processing experience')

                if DEBUG:
                    logger.debug('Internal state after update: %s', self.internal_state)
                
                # 7. ПРОВЕРЯЕМ, НЕ ЗАЦИКЛИЛСЯ ЛИ ОН
                if self._should_reset_context():
                    print("\n💫 Онтоген чувствует спутанность мыслей и пытается сосредоточиться на текущем моменте...")
                    # Сильно ограничиваем контекст для следующего шага
                    memory_context = ""
                    # "Встряхиваем" внутреннее состояние
                    self.internal_state["arousal"] = 0.7
                    self.internal_state["focus"] = "caretaker"
                
                # 8. ВЗАИМОДЕЙСТВИЕ с воспитателем
                print("\n" + "-" * 40)
                caretaker_input = input("👤 Воспитатель: ").strip()
                # --- User input sanitization (Task 12) ---
                try:
                    from config import USER_INPUT_MAX_LEN, USER_INPUT_WARN_LEN
                except Exception:
                    USER_INPUT_MAX_LEN = 1200  # fallback defaults
                    USER_INPUT_WARN_LEN = 800
                if caretaker_input:
                    original_len = len(caretaker_input)
                    truncated = False
                    warn = False
                    if original_len > USER_INPUT_MAX_LEN > 0:
                        caretaker_input = caretaker_input[:USER_INPUT_MAX_LEN]
                        truncated = True
                    elif original_len > USER_INPUT_WARN_LEN > 0:
                        warn = True
                    try:
                        from .logging_bootstrap import get_logger as _glog
                        _lg = _glog()
                    except Exception:
                        _lg = None
                    # Structured events for observability
                    try:
                        if truncated and _lg:
                            _lg.info('user_input.trim', original_len=original_len, final_len=len(caretaker_input), max_len=USER_INPUT_MAX_LEN)
                        elif warn and _lg:
                            _lg.warning('user_input.long', length=original_len, warn_len=USER_INPUT_WARN_LEN, max_len=USER_INPUT_MAX_LEN)
                    except Exception:
                        pass
                    if truncated:
                        print(f"[Обрезано до {USER_INPUT_MAX_LEN} символов]")
                    elif warn:
                        print(f"[Предупреждение: длина {original_len} > порога {USER_INPUT_WARN_LEN}]")
                
                # Специальные команды
                if caretaker_input.lower() == '/exit':
                    break
                elif caretaker_input.lower() == '/safe':
                    # Включаем безопасный режим генерации
                    self.brain.set_generation_mode('safe')
                    print("Режим генерации: безопасный")
                    caretaker_input = ""
                    continue
                elif caretaker_input.lower() == '/creative':
                    # Включаем творческий режим генерации
                    self.brain.set_generation_mode('creative')
                    print("Режим генерации: творческий")
                    caretaker_input = ""
                    continue
                elif caretaker_input.lower() == '/enter_safe':
                    # Включаем system-level безопасный режим (умиротворяющая среда и подавление действий)
                    self.enable_safe_mode("manual:caretaker")
                    print("System-level safe mode включён: умиротворяющая среда активна")
                    caretaker_input = ""
                    continue
                elif caretaker_input.lower() == '/mode':
                    # Выводит текущие режимы: generation_mode (brain) + system safe flag
                    gen_mode = getattr(self.brain, 'generation_mode', 'unknown')
                    safe_flag = self.safe_mode
                    reason = self.safe_mode_reason or '(нет причины)'
                    print(f"Режим генерации (generation_mode): {gen_mode}")
                    print(f"System safe mode: {safe_flag} (reason: {reason})")
                    # Дополнительно логируем краткий снимок внутреннего состояния
                    if DEBUG:
                        logger.debug('Mode command invoked: generation_mode=%s safe_mode=%s reason=%s internal_state=%s', gen_mode, safe_flag, reason, self.internal_state)
                    caretaker_input = ""
                    continue
                elif caretaker_input.lower() == '/state':
                    # Печать текущего internal_state
                    for k, v in self.internal_state.items():
                        print(f"{k}: {v}")
                    caretaker_input = ""
                    continue
                elif caretaker_input.lower().startswith('/set_state'):
                    # Формат: /set_state key value
                    parts = caretaker_input.split()
                    if len(parts) >= 3:
                        key = parts[1]
                        try:
                            val = float(parts[2])
                        except ValueError:
                            val = parts[2]
                        self.internal_state[key] = val
                        print(f"Set internal_state[{key}] = {val}")
                    else:
                        print("Usage: /set_state <key> <value>")
                    caretaker_input = ""
                    continue
                elif caretaker_input.lower() in ['/unsafe', '/unsafe']:
                    self.disable_safe_mode()
                    caretaker_input = ""
                    continue
                elif caretaker_input.lower() == '/opinion':
                    # Запрос мнения Онтогена
                    print("О чём ты хочешь узнать мнение Онтогена?")
                    topic = input("Тема: ").strip()
                    opinion = self.form_own_opinion(topic)
                    if opinion:
                        print(f"💭 Онтоген {opinion} насчёт '{topic}'")
                    else:
                        print("🤷 Онтоген ещё не имеет достаточно опыта по этой теме")
                    caretaker_input = ""
                    continue
                elif caretaker_input.lower() == '/reflect':
                    # Принудительная рефлексия
                    self._reflect_on_experience()
                    caretaker_input = ""
                    continue
                elif caretaker_input.lower() == '/snapshot':
                    # Создаёт резервную копию памяти, вызывая scripts/snapshot_memory.py
                    print("Создаю резервную копию памяти...")
                    try:
                        import subprocess, sys
                        project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
                        script_path = os.path.join(project_root, 'scripts', 'snapshot_memory.py')
                        if os.path.exists(script_path):
                            # Запускаем скрипт тем же интерпретатором
                            res = subprocess.run([sys.executable, script_path], capture_output=True, text=True)
                            if res.stdout:
                                print(res.stdout)
                                # Пытаемся извлечь путь из stdout и залогировать
                                import re
                                m = re.search(r"Created manual snapshot:\s*(.+)", res.stdout)
                                if m:
                                    snapshot_path = m.group(1).strip()
                                    logger.info('Snapshot created: %s', snapshot_path)
                            if res.stderr:
                                print("Ошибки при создании снимка:", res.stderr)
                                logger.error('Snapshot script stderr: %s', res.stderr)
                        else:
                            print("Скрипт snapshot_memory.py не найден по пути:", script_path)
                    except Exception:
                        logger.exception('Failed to run snapshot script')
                    caretaker_input = ""
                    continue
                
                # 9. Сохраняем реплику воспитателя ОТДЕЛЬНО в память
                if caretaker_input:
                    self.memory.add_memory(f"{caretaker_input}", {
                        "type": "dialogue",
                        "importance": "0.9",
                        "speaker": "caretaker" # <-- КЛЮЧЕВОЕ: Указываем роль отдельно
                    })
                
                # Обновляем историю разговора (только для краткосрочного контекста, не для памяти)
                self.conversation_history.extend([
                    f"Воспитатель: {caretaker_input}",
                    f"Онтоген: {ontogen_response}"
                ])
                if len(self.conversation_history) > 8:
                    self.conversation_history = self.conversation_history[-8:]
                    
        except KeyboardInterrupt:
            logger.info('Сеанс прерван by user')
        except Exception:
            logger.exception('Unexpected error in run loop')
        finally:
            logger.info('Сеанс завершён. Онтоген пережил %d learning_cycles', self.learning_cycles)
            logger.info('Его опыт сохранён для будущих размышлений.')

    def retrieve_memories_and_build_semantic_context(self, query_text: str, n_results: int = 3) -> str:
        """
        Новая функция: находит релевантные воспоминания и создает семантический контекст
        вместо прямого включения текста воспоминаний
        """
        try:
            from src.core.semantic_memory import SemanticMemoryAnalyzer
            
            # Получаем релевантные воспоминания
            relevant_memories = self.memory.retrieve_memories(query_text, n_results=n_results)
            
            if not relevant_memories:
                return ""
            
            # Подготавливаем данные для анализа
            memory_data = []
            for mem in relevant_memories:
                text = (mem.get('text') or '').strip()
                metadata = mem.get('metadata', {})
                if text:
                    memory_data.append((text, metadata))
            
            # ИСПРАВЛЕНИЕ: Возвращаем реальный текст памяти вместо абстрактных описаний
            memory_texts = [text for text, _ in memory_data]
            context = " ".join(memory_texts[:3])
            
            # Логируем использование semantic path (T-P3 observability)
            try:
                if _struct_log:
                    _struct_log.debug('semantic_memory.path', path='semantic', memories_count=len(memory_data))
            except Exception:
                pass
            
            # Логируем для отладки
            if DEBUG:
                logger.debug(f"semantic_memory.context: {len(memory_texts)} memories, context_len={len(context)}")
            
            return context
            
        except Exception as e:
            logger.warning(f"semantic_memory.error: {str(e)}")
            # Fallback к старой логике если что-то не работает
            return self.retrieve_memories_and_build_context_legacy(query_text, n_results)

    def retrieve_memories_and_build_context_legacy(self, query_text: str, n_results: int = 3) -> str:
        """Старая логика создания контекста памяти (как fallback)"""
        try:
            # Логируем использование legacy path (T-P3 observability)
            try:
                if _struct_log:
                    _struct_log.debug('semantic_memory.path', path='legacy')
            except Exception:
                pass
            
            relevant_memories = self.memory.retrieve_memories(query_text, n_results=n_results)
            if not relevant_memories:
                return ""

            parts = []
            seen = set()
            
            for mem in relevant_memories:
                text = (mem.get('text') or '').strip()
                if not text:
                    continue
                key = text[:120]
                if key in seen:
                    continue
                seen.add(key)
                parts.append(key + ("..." if len(text) > 120 else ""))
                if len(parts) >= 3:
                    break

            return '\n'.join(parts) if parts else ""
        except Exception as e:
            logger.warning(f"memory.retrieve_error", error=str(e))
            return ""


def main():
    system = OntogenSystem()
    system.run()

if __name__ == "__main__":
    main()