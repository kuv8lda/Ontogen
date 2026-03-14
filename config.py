import os

# Путь к каталогу базы памяти. По умолчанию храним в data/memory_db
# Можно переопределить переменной окружения ONT_MEMORY_DB
MEMORY_DB_PATH = os.getenv('ONT_MEMORY_DB', os.path.join(os.path.dirname(__file__), 'data', 'memory_db'))

# Флаг отладки: установите ONT_DEBUG=1 в окружении для включения подробного логирования
DEBUG = os.getenv('ONT_DEBUG', '0') in ('1', 'true', 'True')

# По умолчанию запускать Онтогена в безопасном режиме (ожидает подтверждение воспитателя)
START_IN_SAFE = os.getenv('ONT_START_IN_SAFE', '0') in ('1', 'true', 'True')

# === НОВЫЕ НАСТРОЙКИ ДЛЯ ЕСТЕСТВЕННОСТИ ОНТОГЕНА ===

# Базовая температура для генерации (вместо жестко заданной)
# Повышенная для более естественных ответов
NATURAL_BASE_TEMPERATURE = float(os.getenv('ONT_NATURAL_BASE_TEMPERATURE', '0.7'))

# Включить естественную динамику параметров генерации на основе эмоционального состояния
ENABLE_NATURAL_GENERATION = os.getenv('ONT_ENABLE_NATURAL_GENERATION', '1') in ('1', 'true', 'True')

# Сохранять важные эмоциональные повторы в памяти (даже при дубликате хэша)
PRESERVE_EMOTIONAL_MEMORY = os.getenv('ONT_PRESERVE_EMOTIONAL_MEMORY', '1') in ('1', 'true', 'True')

# Улучшенная фильтрация ответов (сохраняет эмоциональность)
USE_IMPROVED_RESPONSE_FILTER = os.getenv('ONT_USE_IMPROVED_RESPONSE_FILTER', '1') in ('1', 'true', 'True')

# Максимальная длина естественного ответа (0 = без ограничений)
NATURAL_MAX_RESPONSE_LENGTH = int(os.getenv('ONT_NATURAL_MAX_RESPONSE_LENGTH', '400'))

# === КОНЕЦ НОВЫХ НАСТРОЕК ===

# Настройки выбора бэкенда/модели
# Принудительно попытаться использовать Saiga (llama_cpp). Установите ONT_FORCE_SAIGA=1
FORCE_SAIGA = os.getenv('ONT_FORCE_SAIGA', '0') in ('1', 'true', 'True')
# Если нужно задать явный путь к файлу модели для Saiga, укажите ONT_SAIGA_MODEL_PATH
SAIGA_MODEL_PATH = os.getenv('ONT_SAIGA_MODEL_PATH', '') or None

# Подавление громких сообщений загрузчика модели (через env ONT_QUIET_MODEL_LOAD=1)
QUIET_MODEL_LOAD = os.getenv('ONT_QUIET_MODEL_LOAD', '0') in ('1', 'true', 'True')

# Временная опция: логировать изменения внутренних параметров поведения в консоль
LOG_BEHAVIOR_CHANGES = os.getenv('ONT_LOG_BEHAVIOR_CHANGES', '1') in ('1', 'true', 'True')

# Минимальная значимая новизна по semantic embeddings.
# Если semantic novelty < SEMANTIC_MIN_NOVELTY, будет выполнен fallback на TF-IDF.
SEMANTIC_MIN_NOVELTY = float(os.getenv('ONT_SEMANTIC_MIN_NOVELTY', '0.02'))
# Минимальная новизна для сохранения в память. Если computed novelty < MEMORY_STORE_MIN_NOVELTY,
# запись опускается как неинформативная. Можно переопределить через ONT_MEMORY_STORE_MIN_NOVELTY.
MEMORY_STORE_MIN_NOVELTY = float(os.getenv('ONT_MEMORY_STORE_MIN_NOVELTY', '0.02'))
# If true, rebuild TF-IDF index in background thread after new memories are added (cheap, optional)
MEMORY_TFIDF_BACKGROUND_REBUILD = os.getenv('ONT_MEMORY_TFIDF_BACKGROUND_REBUILD', '0') in ('1', 'true', 'True')
# Master enable switch for TF-IDF novelty path (soft-disable without code removal). Default=1.
MEMORY_TFIDF_ENABLED = os.getenv('ONT_MEMORY_TFIDF_ENABLED', '1') in ('1','true','True')
# If true, attempt an eager background TF-IDF build at Memory initialization time.
# Useful to prepare novelty scoring early (set ONT_MEMORY_TFIDF_EAGER_BUILD=1 to enable).
MEMORY_TFIDF_EAGER_BUILD = os.getenv('ONT_MEMORY_TFIDF_EAGER_BUILD', '0') in ('1', 'true', 'True')
# Минимальное число документов для построения TF-IDF индекса (иначе индекс не строится, новизна=0)
MEMORY_TFIDF_MIN_DOCS = int(os.getenv('ONT_MEMORY_TFIDF_MIN_DOCS', '1'))
# Кулдаун (сек) между перестройками TF-IDF индекса (защита от thrash)
MEMORY_TFIDF_REBUILD_COOLDOWN_SEC = float(os.getenv('ONT_MEMORY_TFIDF_REBUILD_COOLDOWN_SEC', '0.75'))
# Мультипликатор увеличения базового cooldown при росте числа документов (адаптивная разгрузка). 0=выкл.
MEMORY_TFIDF_COOLDOWN_SCALE = float(os.getenv('ONT_MEMORY_TFIDF_COOLDOWN_SCALE', '0.00015'))
# Верхняя граница адаптивного cooldown (сек), 0=без лимита.
MEMORY_TFIDF_COOLDOWN_MAX = float(os.getenv('ONT_MEMORY_TFIDF_COOLDOWN_MAX', '8.0'))
# Максимальное число подряд defer/timeout TF-IDF rebuild до включения троттлинга (смягчение thrash).
MEMORY_TFIDF_DEFER_MAX_STREAK = int(os.getenv('ONT_MEMORY_TFIDF_DEFER_MAX_STREAK', '3'))
# При sampling (слишком много документов) брать только последние N для ускоренного индекса.
MEMORY_TFIDF_SAMPLING_DOCS = int(os.getenv('ONT_MEMORY_TFIDF_SAMPLING_DOCS', '2000'))
# Жёсткий мягкий лимит на суммарный объём текста (символы), участвующий в TF-IDF перестройке.
# Если суммарная длина документов превышает лимит и лимит > 0 — перестройка пропускается (отложена),
# чтобы избежать долгих блокирующих fit() при росте базы. Настраивается через ONT_MEMORY_TFIDF_MAX_TOTAL_CHARS.
MEMORY_TFIDF_MAX_TOTAL_CHARS = int(os.getenv('ONT_MEMORY_TFIDF_MAX_TOTAL_CHARS', '0'))
# Порог (сек) для логирования предупреждения о «медленной» перестройке TF-IDF.
# Если фактическое время > порога и порог > 0 — пишем event=memory.tfidf.rebuild.slow.
MEMORY_TFIDF_BUILD_WARN_SEC = float(os.getenv('ONT_MEMORY_TFIDF_BUILD_WARN_SEC', '4.0'))
# Таймаут (сек) мягкого контроля: если оценочная сложность перестройки (docs * avg_len) / PERF_DIV > TIMEOUT
# превышает лимит, перестройка пропускается. Это эвристика, не точный таймер. 0 = выключено.
MEMORY_TFIDF_BUILD_TIMEOUT_HEURISTIC = float(os.getenv('ONT_MEMORY_TFIDF_BUILD_TIMEOUT_HEURISTIC', '0'))
# Делитель производительности (символов в секунду на условную единицу). Чем больше, тем более консервативная оценка.
MEMORY_TFIDF_PERF_DIV = float(os.getenv('ONT_MEMORY_TFIDF_PERF_DIV', '25000'))
# Optional: use HF transformers sentiment pipeline if available. Disabled by default.
USE_HF_SENTIMENT = os.getenv('ONT_USE_HF_SENTIMENT', '0') in ('1', 'true', 'True')
# Name of sentiment model for transformers pipeline. Keep small model by default.
SENTIMENT_MODEL = os.getenv('ONT_SENTIMENT_MODEL', 'distilbert-base-uncased-finetuned-sst-2-english')
# Internal state decay rates
# T-MEMORY-004: Arousal floor fix - slower decay, higher minimum
EMOTION_DECAY_FAST = float(os.getenv('ONT_EMOTION_DECAY_FAST', '0.98'))  # applied each step to arousal (was 0.95)
MOOD_DECAY_SLOW = float(os.getenv('ONT_MOOD_DECAY_SLOW', '0.995'))  # applied to mood/valence long-term

# --- Multilayer decay (experimental) ---
# Master enable switch: when disabled (0) legacy single-layer behavior is preserved.
MULTILAYER_DECAY_ENABLE = os.getenv('ONT_MULTILAYER_DECAY_ENABLE', '1') in ('1','true','True')
# Blending coefficient for fast component contribution to final public trust value.
TRUST_FAST_ALPHA = float(os.getenv('ONT_TRUST_FAST_ALPHA', '0.4'))
# Blending coefficient for fast component contribution to final public valence value.
VALENCE_FAST_ALPHA = float(os.getenv('ONT_VALENCE_FAST_ALPHA', '0.35'))
# Slow layer exponential decay (close to 1). If not set, fallback to MOOD_DECAY_SLOW semantics.
TRUST_SLOW_DECAY = float(os.getenv('ONT_TRUST_SLOW_DECAY', os.getenv('ONT_MOOD_DECAY_SLOW', '0.995')))
VALENCE_SLOW_DECAY = float(os.getenv('ONT_VALENCE_SLOW_DECAY', os.getenv('ONT_MOOD_DECAY_SLOW', '0.995')))
# Curiosity passive decay factor (applied before adding new deltas). 0.0/1.0 edge values are clamped later.
CURIOSITY_DECAY = float(os.getenv('ONT_CURIOSITY_DECAY', '0.985'))
# Disable second novelty-driven curiosity gain (post dynamics) when multilayer enabled (default 1 = disable duplication).
DISABLE_SECOND_NOVELTY_GAIN = os.getenv('ONT_DISABLE_SECOND_NOVELTY_GAIN', '1') in ('1','true','True')

# Timeouts (seconds) for potentially long initializations. Tune if you have slow disks/IO.
# Timeout for Saiga/llama model load. If the loader does not finish within this many seconds,
# initialization will raise a TimeoutError to avoid blocking the process indefinitely.
SAIGA_MODEL_LOAD_TIMEOUT = int(os.getenv('ONT_SAIGA_MODEL_LOAD_TIMEOUT', '300'))

# Timeout for building semantic (sentence-transformers) index in Memory.
# If model loading + encoding does not finish within this window, the semantic path will be
# disabled for the current process to avoid repeated blocking attempts.
MEMORY_SEMANTIC_BUILD_TIMEOUT = int(os.getenv('ONT_MEMORY_SEMANTIC_BUILD_TIMEOUT', '120'))

# Blending factor for semantic vs TF-IDF novelty when both available (0<alpha<1). Default 0.6.
SEMANTIC_NOVELTY_ALPHA = float(os.getenv('ONT_SEMANTIC_NOVELTY_ALPHA', '0.6'))
# Defensive clamp to [0,1]; tests rely on out-of-range values being coerced not raising.
if SEMANTIC_NOVELTY_ALPHA < 0.0:
	SEMANTIC_NOVELTY_ALPHA = 0.0
elif SEMANTIC_NOVELTY_ALPHA > 1.0:
	SEMANTIC_NOVELTY_ALPHA = 1.0
# Minimum number of stored documents before semantic novelty path is considered.
SEMANTIC_NOVELTY_MIN_DOCS = int(os.getenv('ONT_SEMANTIC_NOVELTY_MIN_DOCS', '25'))
"""Semantic index auto-rebuild trigger parameters.

If enough new memories arrive or average semantic novelty deteriorates, we mark semantic index
for rebuild (flag _needs_semantic_rebuild) to keep embeddings fresh without rebuilding too often.

Conditions OR-combined:
 1) Added at least MEMORY_SEMANTIC_REBUILD_MIN_NEW docs since last rebuild AND
	 (new_docs / total_docs) >= MEMORY_SEMANTIC_REBUILD_FRACTION
 2) Rolling mean semantic novelty (over last MEMORY_SEMANTIC_REBUILD_ROLL_WINDOW additions)
	 falls below MEMORY_SEMANTIC_REBUILD_MIN_AVG_NOVELTY.
"""
MEMORY_SEMANTIC_REBUILD_MIN_NEW = int(os.getenv('ONT_MEMORY_SEMANTIC_REBUILD_MIN_NEW', '30'))
MEMORY_SEMANTIC_REBUILD_FRACTION = float(os.getenv('ONT_MEMORY_SEMANTIC_REBUILD_FRACTION', '0.15'))
MEMORY_SEMANTIC_REBUILD_ROLL_WINDOW = int(os.getenv('ONT_MEMORY_SEMANTIC_REBUILD_ROLL_WINDOW', '50'))
MEMORY_SEMANTIC_REBUILD_MIN_AVG_NOVELTY = float(os.getenv('ONT_MEMORY_SEMANTIC_REBUILD_MIN_AVG_NOVELTY', '0.18'))
"""Cooldown (seconds) after успешной перестройки semantic индекса, чтобы не rebuild-ить слишком часто."""
MEMORY_SEMANTIC_REBUILD_COOLDOWN_SEC = int(os.getenv('ONT_MEMORY_SEMANTIC_REBUILD_COOLDOWN_SEC', '300'))

"""Жёсткий верхний предел на размер semantic batch при перестроении (защита от OOM). 0 = без лимита."""
MEMORY_SEMANTIC_REBUILD_MAX_BATCH = int(os.getenv('ONT_MEMORY_SEMANTIC_REBUILD_MAX_BATCH', '0'))
"""Дополнительные лимиты и параметры устойчивости (P0)."""
# Максимальное число признаков TF-IDF (раньше было жёстко 4096). 0 = значение по умолчанию (4096 fallback в коде).
MEMORY_TFIDF_MAX_FEATURES = int(os.getenv('ONT_MEMORY_TFIDF_MAX_FEATURES', '0'))
# Ограничение числа документов, участвующих в TF-IDF индексе (берём самые новые). 0 = без лимита.
MEMORY_TFIDF_MAX_DOCS = int(os.getenv('ONT_MEMORY_TFIDF_MAX_DOCS', '0'))
# Максимальное число документов в semantic индексе (обрезаем старые при encode). 0 = без лимита.
MEMORY_SEMANTIC_MAX_DOCS = int(os.getenv('ONT_MEMORY_SEMANTIC_MAX_DOCS', '0'))
# Порог неудачных подряд semantic rebuild перед автоотключением semantic пути.
MEMORY_SEMANTIC_MAX_FAILS = int(os.getenv('ONT_MEMORY_SEMANTIC_MAX_FAILS', '3'))
# Окно (кол-во последних хэшей) для dedup по SHA1 (ускоряет проверку дубликатов). 0 = выключено.
MEMORY_DEDUP_HASH_WINDOW = int(os.getenv('ONT_MEMORY_DEDUP_HASH_WINDOW', '256'))

# --- Semantic rebuild soft guard additions (stability hardening) ---
# Soft timeout (seconds) for semantic rebuild worker (encoding phase). 0 = disabled (only hard timeout applies).
# If exceeded, we abort embedding accumulation and mark rebuild as aborted; semantic path stays disabled until next trigger.
MEMORY_SEMANTIC_SOFT_TIMEOUT_SEC = float(os.getenv('ONT_MEMORY_SEMANTIC_SOFT_TIMEOUT_SEC', '0'))
# Soft timeout (seconds) for TF-IDF rebuild (chunked build + abort). 0 = disabled.
MEMORY_TFIDF_SOFT_TIMEOUT_SEC = float(os.getenv('ONT_MEMORY_TFIDF_SOFT_TIMEOUT_SEC', '0'))
# Жёсткий таймаут (сек) для перестройки TF-IDF. 0 = отключено. Если превышен, перестройка
# прерывается (старый индекс сохраняется), выставляется _needs_tfidf_rebuild=True и логируется
# событие memory.tfidf.rebuild.abort reason=hard_timeout. Используйте консервативные значения
# (например 8-15 сек) во избежание частых прерываний на медленных машинах.
MEMORY_TFIDF_BUILD_HARD_TIMEOUT_SEC = float(os.getenv('ONT_MEMORY_TFIDF_BUILD_HARD_TIMEOUT_SEC', '0'))
# Enable structured latency logging for semantic rebuilds (start/finish/abort). 1=enabled, 0=disabled.
MEMORY_SEMANTIC_LATENCY_LOG = os.getenv('ONT_MEMORY_SEMANTIC_LATENCY_LOG', '1') in ('1','true','True')
# Частота логирования latency новизны (каждый N-й вызов). 0 = отключить latency лог.
MEMORY_NOVELTY_LATENCY_LOG_EVERY = int(os.getenv('ONT_MEMORY_NOVELTY_LATENCY_LOG_EVERY', '50'))
"""Как часто логировать агрегированные счётчики пропусков памяти (0=выкл)."""
MEMORY_SKIP_COUNTER_LOG_EVERY = int(os.getenv('ONT_MEMORY_SKIP_COUNTER_LOG_EVERY', '0'))

# Sentiment analysis runtime safeguards
"""Таймаут (сек) для HF sentiment inference (0=без таймаута, но не рекомендуется для продакшн)."""
SENTIMENT_TIMEOUT_SEC = float(os.getenv('ONT_SENTIMENT_TIMEOUT_SEC', '6.0'))
"""Размер LRU кэша результатов sentiment (0=выкл)."""
SENTIMENT_CACHE_SIZE = int(os.getenv('ONT_SENTIMENT_CACHE_SIZE', '128'))
"""Логирование агрегированных причин пропуска/сбоев sentiment анализа.
ONT_LOG_SENTIMENT_SKIPS=0 отключает накопление счётчиков (уменьшает накладные расходы).
"""
SENTIMENT_LOG_SKIPS = os.getenv('ONT_LOG_SENTIMENT_SKIPS', '1') in ('1','true','True')
"""Как часто (каждый N-й накопленный пропуск) писать агрегированный лог metrics.sentiment_skips. 0=никогда."""
SENTIMENT_SKIP_LOG_EVERY = int(os.getenv('ONT_SENTIMENT_SKIP_LOG_EVERY', '50'))

# Асинхронная (фоновая) предварительная загрузка HF sentiment модели.
# ONT_SENTIMENT_PRELOAD=1 запустит поток при инициализации системы, не блокируя первый шаг.
SENTIMENT_PRELOAD = os.getenv('ONT_SENTIMENT_PRELOAD', '0') in ('1','true','True')
# Жёсткий предел длины пользовательского ввода (символы) в интерактивном режиме.
USER_INPUT_MAX_LEN = int(os.getenv('ONT_USER_INPUT_MAX_LEN', '1200'))
# Порог предупреждения: если превышено USER_INPUT_WARN_LEN, логируем warning и обрезаем.
USER_INPUT_WARN_LEN = int(os.getenv('ONT_USER_INPUT_WARN_LEN', '800'))

# Управление размером логов: максимальный размер одного CSV (байты) прежде чем начать новый файл.
# 0 = без ограничения (не рекомендуется для долгих запусков).
LOG_MAX_CSV_BYTES = int(os.getenv('ONT_LOG_MAX_CSV_BYTES', '0'))
# Atomic write включение для критичных CSV/backup файлов (создание *.tmp и os.replace).
ATOMIC_WRITES = os.getenv('ONT_ATOMIC_WRITES', '1') in ('1','true','True')
# Atomic backup swap for memory backups (temp dir + os.replace). 1=enabled.
MEMORY_BACKUP_ATOMIC = os.getenv('ONT_MEMORY_BACKUP_ATOMIC', '1') in ('1','true','True')


# Feature flag: disable legacy CSV metrics/dynamics writing (migration to structured logging only).
# По умолчанию отключено (P0: structured logging only). Можно включить через ONT_DISABLE_LEGACY_CSV_METRICS=0 для отладки.
DISABLE_LEGACY_CSV_METRICS = (
	os.getenv('ONT_DISABLE_LEGACY_CSV_METRICS', '1') in ('1','true','True') or
	os.getenv('ONT_DISABLE_METRICS_CSV', '1') in ('1','true','True')
)

# Unified Metrics master enable (JSONL emission). CSV optional sub-flag.
METRICS_UNIFIED_ENABLE = os.getenv('ONT_METRICS_UNIFIED_ENABLE', '0') in ('1','true','True')
METRICS_UNIFIED_CSV_ENABLE = os.getenv('ONT_METRICS_UNIFIED_CSV', '0') in ('1','true','True')

# Период агрегирования метрик (mean/median/std) перед логированием metrics.aggregate.
# 0 = отключено. Используется в OntogenSystem._update_internal_state.
AGGREGATE_METRICS_EVERY = int(os.getenv('ONT_AGGREGATE_METRICS_EVERY', '0'))

# Коэффициент влияния новизны на рост curiosity (ранее был жёстко 0.1 в коде).
# Значение в диапазоне [0,1], но мы дополнительно клэмпим в месте применения.
NOVELTY_CURIOSITY_GAIN = float(os.getenv('ONT_NOVELTY_CURIOSITY_GAIN', '0.1'))

# Toggle for non-linear generation parameter adjustment (adjust_generation_params). 1=enabled (default).
GENPARAMS_NONLINEAR = os.getenv('ONT_GENPARAMS_NONLINEAR', '1') in ('1','true','True')
# Mapping version: V1 (linear) or V2 (non-linear sigmoid). Default V2.
ONT_GEN_MAPPING_V2 = os.getenv('ONT_GEN_MAPPING_V2', '1') in ('1','true','True')

# --- Resource guard for semantic model loading ---
# If enabled, semantic index build will first check available RAM against thresholds.
# ONT_SEMANTIC_GUARD_ENABLE=1 turns on the guard (default off for backward compatibility).
SEMANTIC_GUARD_ENABLE = os.getenv('ONT_SEMANTIC_GUARD_ENABLE', '0') in ('1','true','True')
# Minimum free RAM (bytes) required to attempt semantic model load. 0 = ignore.
SEMANTIC_GUARD_MIN_FREE_BYTES = int(os.getenv('ONT_SEMANTIC_GUARD_MIN_FREE_BYTES', '0'))
# Fraction (0..1) of total RAM that must remain free after hypothetical load; heuristic only.
SEMANTIC_GUARD_MIN_FREE_FRACTION = float(os.getenv('ONT_SEMANTIC_GUARD_MIN_FREE_FRACTION', '0.0'))

# --- Thread usage guard (P0 Task 12) ---
# Мягкий порог количества потоков: при превышении логируем предупреждение (event=thread.guard.soft)
THREAD_SOFT_LIMIT = int(os.getenv('ONT_THREAD_SOFT_LIMIT', '120'))
# Порог деградации: при превышении отключаем фоновые rebuild TF-IDF и другие второстепенные фоновые задачи
THREAD_DISABLE_BACKGROUND_AT = int(os.getenv('ONT_THREAD_DISABLE_BACKGROUND_AT', '160'))
# Частота проверок в основном цикле (каждые N шагов). 0 = проверять только при инициализации.
THREAD_GUARD_POLL_EVERY = int(os.getenv('ONT_THREAD_GUARD_POLL_EVERY', '25'))

# --- Trust / Valence Buffer (experimental smoothing, P1 spec) ---
TRUST_VALENCE_BUFFER = os.getenv('ONT_TRUST_VALENCE_BUFFER', '0') in ('1','true','True')
TRUST_BUFFER_SIZE = int(os.getenv('ONT_TRUST_BUFFER_SIZE', '20'))
VALENCE_BUFFER_SIZE = int(os.getenv('ONT_VALENCE_BUFFER_SIZE', '20'))
TRUST_GAIN = float(os.getenv('ONT_TRUST_GAIN', '0.04'))
VALENCE_GAIN = float(os.getenv('ONT_VALENCE_GAIN', '0.04'))
TRUST_DECAY = float(os.getenv('ONT_TRUST_DECAY', '0.995'))
VALENCE_DECAY = float(os.getenv('ONT_VALENCE_DECAY', '0.995'))
TRUST_VALENCE_BUFFER_LOG_EVERY = int(os.getenv('ONT_TRUST_VALENCE_BUFFER_LOG_EVERY', '100'))

# --- Saturation & Soft Caps (T-P2-021) ---
TRUST_SAT_CAP = float(os.getenv('ONT_TRUST_SAT_CAP', '0.95'))
VALENCE_SAT_CAP = float(os.getenv('ONT_VALENCE_SAT_CAP', '0.95'))

# --- Intrinsic Reward Weights (T-P2-026) ---
IR_WEIGHT_NOVELTY = float(os.getenv('ONT_IR_WEIGHT_NOVELTY', '0.4'))
IR_WEIGHT_SURPRISE = float(os.getenv('ONT_IR_WEIGHT_SURPRISE', '0.3'))
IR_WEIGHT_PRED_ERR = float(os.getenv('ONT_IR_WEIGHT_PRED_ERR', '0.3'))

# --- Mapping V1 vs V2 (T-P2-023) ---
# Already defined above as ONT_GEN_MAPPING_V2

# --- TF-IDF deferred / sentiment latency instrumentation (added P0 stability) ---
# Логировать каждые N накопленных deferred событий (size/timeout) перестройки TF-IDF (0=выкл)
MEMORY_TFIDF_DEFER_LOG_EVERY = int(os.getenv('ONT_MEMORY_TFIDF_DEFER_LOG_EVERY', '25'))
# Частота логирования latency успешной HF sentiment инференса (0=выкл)
SENTIMENT_LATENCY_LOG_EVERY = int(os.getenv('ONT_SENTIMENT_LATENCY_LOG_EVERY', '0'))

# --- Rolling window metrics (novelty / sentiment) ---
# Master enable switch for rolling window emission
WINDOW_METRICS_ENABLE = os.getenv('ONT_WINDOW_METRICS_ENABLE', '0') in ('1','true','True')
# Window sizes (0 или <2 деактивирует соответствующее окно)
WINDOW_NOVELTY_SIZE = int(os.getenv('ONT_WINDOW_NOVELTY_SIZE', '200'))
WINDOW_SENTIMENT_SIZE = int(os.getenv('ONT_WINDOW_SENTIMENT_SIZE', '200'))
# Emit every N internal_state updates (0=disable emission)
WINDOW_EMIT_EVERY = int(os.getenv('ONT_WINDOW_EMIT_EVERY', '50'))
# Percentiles to compute (comma-separated floats 0..100)
WINDOW_PERCENTILES = [
	float(p) for p in os.getenv('ONT_WINDOW_PERCENTILES', '5,25,50,75,95').split(',')
	if p.strip()
]

# --- Clamp logging (stability instrumentation) ---
# Как часто (каждый N-й агрегированный случай) логировать event state.clamp.applied.
# 0 = не логировать (по умолчанию чтобы исключить шум). Установите ONT_CLAMP_LOG_EVERY=50, например.
CLAMP_LOG_EVERY = int(os.getenv('ONT_CLAMP_LOG_EVERY', '0'))
# Emit per-key clamp events (trust.clamp / valence.clamp / curiosity.clamp) every time they occur.
# Disabled by default to avoid log noise; tests can enable via ONT_EMIT_PER_KEY_CLAMP=1.
EMIT_PER_KEY_CLAMP = os.getenv('ONT_EMIT_PER_KEY_CLAMP', '0') in ('1','true','True')

# --- TF-IDF refinement additions ---
# Переопределяем значение новизны при пустой памяти (по умолчанию 1.0). Диапазон [0,1].
MEMORY_FIRST_DOC_NOVELTY = float(os.getenv('ONT_MEMORY_FIRST_DOC_NOVELTY', '1.0'))
# Порог количества документов для «прогрева» TF-IDF — при достижении логируем одноразовое событие.
MEMORY_TFIDF_WARMUP_DOCS = int(os.getenv('ONT_MEMORY_TFIDF_WARMUP_DOCS', '10'))
# Управление детализацией latency метрик новизны: 0=только debug, 1=логировать structured metrics.novelty_latency
NOVELTY_LATENCY_METRIC_ENABLED = os.getenv('ONT_NOVELTY_LATENCY_METRIC_ENABLED', '1') in ('1','true','True')

# --- Novelty repeat suppression (Wave2) ---
# Если минимальная дистанция (или смешанная новизна) ниже порога NOVELTY_REPEAT_EPS,
# результат новизны клэмпится к значению NOVELTY_REPEAT_CLAMP (по умолчанию 0.03) — усиливает подавление повторов.
# Диапазон значений обоих параметров принудительно ограничивается [0,1]. 0 = отключение механизма.
NOVELTY_REPEAT_EPS = float(os.getenv('ONT_NOVELTY_REPEAT_EPS', '0.015'))
if NOVELTY_REPEAT_EPS < 0.0:
	NOVELTY_REPEAT_EPS = 0.0
elif NOVELTY_REPEAT_EPS > 1.0:
	NOVELTY_REPEAT_EPS = 1.0
NOVELTY_REPEAT_CLAMP = float(os.getenv('ONT_NOVELTY_REPEAT_CLAMP', '0.03'))
if NOVELTY_REPEAT_CLAMP < 0.0:
	NOVELTY_REPEAT_CLAMP = 0.0
elif NOVELTY_REPEAT_CLAMP > 1.0:
	NOVELTY_REPEAT_CLAMP = 1.0

# --- Novelty burst / ordering instrumentation (Wave2) ---
# Размер rolling окна для оценки среднего «burst» (0=выключить). Рекомендуемый диапазон 5..50.
NOVELTY_BURST_WINDOW = int(os.getenv('ONT_NOVELTY_BURST_WINDOW', '20'))
if NOVELTY_BURST_WINDOW < 0:
	NOVELTY_BURST_WINDOW = 0
# Минимальное среднее новизны окна, ниже которого можно считать «затухание» (используется для метрик/будущих адаптаций).
NOVELTY_BURST_MIN_AVG = float(os.getenv('ONT_NOVELTY_BURST_MIN_AVG', '0.25'))
if NOVELTY_BURST_MIN_AVG < 0.0:
	NOVELTY_BURST_MIN_AVG = 0.0
elif NOVELTY_BURST_MIN_AVG > 1.0:
	NOVELTY_BURST_MIN_AVG = 1.0
# Включить лёгкую монотонную коррекцию для коротких восходящих подпоследовательностей (1=да).
NOVELTY_ORDERING_ENABLE = os.getenv('ONT_NOVELTY_ORDERING_ENABLE', '1') in ('1','true','True')
# Максимальная длина подпоследовательности подряд растущих новизен, корректируемой лёгким сглаживанием.
NOVELTY_ORDERING_MAX_LEN = int(os.getenv('ONT_NOVELTY_ORDERING_MAX_LEN', '6'))
if NOVELTY_ORDERING_MAX_LEN < 1:
	NOVELTY_ORDERING_MAX_LEN = 1

# --- TF-IDF Watchdog (stability guard) ---
# Включает потоковый watchdog, отслеживающий зависание фонового TF-IDF rebuild воркера.
# ONT_MEMORY_TFIDF_WATCHDOG=0 отключает. По умолчанию включаем (консервативно), но
# фактический запуск происходит только когда включён фоновой rebuild.
MEMORY_TFIDF_WATCHDOG = os.getenv('ONT_MEMORY_TFIDF_WATCHDOG', '1') in ('1','true','True')
# Таймаут «подозрительного зависания» (сек) без прогресса rebuild до предупреждения и «пинка».
MEMORY_TFIDF_WATCHDOG_HANG_SEC = float(os.getenv('ONT_MEMORY_TFIDF_WATCHDOG_HANG_SEC', '15.0'))
# Интервал опроса состояния (сек) внутри watchdog цикла. Не ставить слишком маленьким в продакшн.
MEMORY_TFIDF_WATCHDOG_POLL_SEC = float(os.getenv('ONT_MEMORY_TFIDF_WATCHDOG_POLL_SEC', '3.0'))

# --- Memory Resource Guard (T-P1-019) ---
# Порог product(docs × features) для TF-IDF матрицы, при превышении логируется рекомендация trim.
MEMORY_TFIDF_TRIM_THRESHOLD = int(os.getenv('ONT_MEMORY_TFIDF_TRIM_THRESHOLD', '1000000'))

# --- Creative Autonomy (T-P4-046) ---
# Кулдаун (шаги) после срабатывания творческого импульса
CREATIVE_IMPULSE_COOLDOWN_RESET = int(os.getenv('ONT_CREATIVE_IMPULSE_COOLDOWN_RESET', '20'))

# --- Internal World (T-P4-049) ---
# Включить Internal World (траектория в семантическом пространстве)
INTERNAL_WORLD_ENABLE = os.getenv('ONT_INTERNAL_WORLD_ENABLE', '0') in ('1', 'true', 'True')
# Количество точек для фиксации PCA компонент (после этого координаты стабильны)
INTERNAL_WORLD_PCA_FIX_AT = int(os.getenv('ONT_INTERNAL_WORLD_PCA_FIX_AT', '50'))
# Путь к логу Internal World (JSONL)
INTERNAL_WORLD_LOG_PATH = os.getenv('ONT_INTERNAL_WORLD_LOG_PATH', 'logs/internal_world.jsonl')

# --- Internal World Decay (T-P4-049 Phase 2) ---
# Включить decay механику (зарастание путей)
INTERNAL_WORLD_DECAY_ENABLE = os.getenv('ONT_INTERNAL_WORLD_DECAY_ENABLE', '0') in ('1', 'true', 'True')
# Каждые N шагов запускать decay
INTERNAL_WORLD_DECAY_EVERY = int(os.getenv('ONT_INTERNAL_WORLD_DECAY_EVERY', '10'))
# Порог времени (секунды) после которого точка начинает зарастать
INTERNAL_WORLD_DECAY_THRESHOLD = float(os.getenv('ONT_INTERNAL_WORLD_DECAY_THRESHOLD', '300.0'))
# Коэффициент decay (умножается на accessibility)
INTERNAL_WORLD_DECAY_RATE = float(os.getenv('ONT_INTERNAL_WORLD_DECAY_RATE', '0.95'))
# Минимальный порог accessibility для фильтрации
INTERNAL_WORLD_ACCESSIBILITY_THRESHOLD = float(os.getenv('ONT_INTERNAL_WORLD_ACCESSIBILITY_THRESHOLD', '0.3'))

# --- Internal World Semantic Window (T-P4-049 Phase 3) ---
# Базовый радиус видимости окна
INTERNAL_WORLD_WINDOW_BASE_RADIUS = float(os.getenv('ONT_INTERNAL_WORLD_WINDOW_BASE_RADIUS', '5.0'))
# Скорость расширения окна
INTERNAL_WORLD_WINDOW_EXPANSION_RATE = float(os.getenv('ONT_INTERNAL_WORLD_WINDOW_EXPANSION_RATE', '0.5'))
# Скорость сужения окна при низком arousal
INTERNAL_WORLD_WINDOW_CONTRACTION_RATE = float(os.getenv('ONT_INTERNAL_WORLD_WINDOW_CONTRACTION_RATE', '0.08'))

# --- Internal World Emergent Height (T-P4-049 Phase 5 Z-axis) ---
# Включить эмерджентную высоту (Z-координата из семантических отношений)
INTERNAL_WORLD_EMERGENT_HEIGHT = os.getenv('ONT_INTERNAL_WORLD_EMERGENT_HEIGHT', '0') in ('1', 'true', 'True')

# --- Phase 5 Components (T-P5-057) ---
# Включить Reality Manager (альтернативные реальности)
REALITY_MANAGER_ENABLE = os.getenv('ONT_REALITY_MANAGER_ENABLE', '0') in ('1', 'true', 'True')
# Включить Smooth Window Manager (плавные переходы)
SMOOTH_WINDOW_ENABLE = os.getenv('ONT_SMOOTH_WINDOW_ENABLE', '0') in ('1', 'true', 'True')
# Включить Climate Generator (климат и обстановка)
CLIMATE_GENERATOR_ENABLE = os.getenv('ONT_CLIMATE_GENERATOR_ENABLE', '0') in ('1', 'true', 'True')

