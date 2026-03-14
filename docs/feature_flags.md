# Feature Flags (Central Layer)

Status: Introduced in Iteration A (Task T-P1-011)

Module: `src/core/feature_flags.py`

## Goals
- Централизовать чтение ONT_* переменных.
- Предоставить кэшируемый слой с invalidate() для тестов.
- Упростить поиск использования и предотвращать расхождение значений по коду.

## Current Flags
| Accessor | ENV | Type | Default | Description |
|----------|-----|------|---------|-------------|
| metrics_unified_enable() | ONT_METRICS_UNIFIED_ENABLE | bool | false | Включить Unified Metrics Emitter (JSONL) |
| metrics_unified_csv() | ONT_METRICS_UNIFIED_CSV | bool | false | Дополнительно писать CSV версию unified metrics |
| gen_mapping_v2() | ONT_GEN_MAPPING_V2 | bool | false | Использовать mapping v2 (sigmoid) вместо baseline v1 |
| surprise_port_enabled() | ONT_SURPRISE_PORT_ENABLED | bool | false | Активировать SurprisePort (будущий порт) |
| enable_semantic_emb() | ONT_ENABLE_SEMANTIC_EMB | bool | true | Мастер-флаг semantic embedding path (T-P4-040) |

## Usage Example
```python
from src.core import feature_flags as ff
if ff.gen_mapping_v2():
    apply_mapping_v2()
```

## Caching & Invalidation
Первый вызов любого аксессора заполняет внутренний кэш. Для тестов, меняющих переменные окружения на лету:
```python
from src.core import feature_flags as ff
ff.invalidate()
os.environ['ONT_GEN_MAPPING_V2'] = '1'
assert ff.gen_mapping_v2() is True
```

## Adding a New Flag
1. Добавить запись в `_SPEC` (name, env, type, default, doc).
2. Добавить typed аксессор.
3. Обновить эту таблицу.
4. (Опционально) тест.

## Testing Strategy
- `tests/test_feature_flags.py` (baseline) проверяет on/off + invalidate().
- При добавлении критичных флагов — smoke сценарий запуска системы с каждым состоянием.

## Semantic Embedding Flag (T-P4-040)

The `enable_semantic_emb()` flag provides centralized control over the semantic embedding path in novelty computation.

### Behavior
- **When enabled (default)**: Semantic path is available if SentenceTransformer or EmbeddingProvider is installed
- **When disabled**: Semantic path is completely bypassed, fallback chain starts with TF-IDF

### Fallback Chain (T-P4-040)
With the semantic flag enabled, the novelty computation follows this fallback chain:
1. **Semantic** (SentenceTransformer or EmbeddingProvider) - if available and enabled
2. **TF-IDF** - if semantic fails or is unavailable
3. **Provider** - alternative embedding provider (if configured)
4. **0.0** - if all paths fail

Each fallback step is logged with reason:
```
event: novelty.fallback
from_path: semantic
to_path: tfidf
reason: semantic_error: RuntimeError
```

### Usage
```python
from src.core import feature_flags as ff

# Check if semantic path is enabled
if ff.enable_semantic_emb():
    # Semantic path will be attempted
    pass
```

### Testing
Set `ONT_ENABLE_SEMANTIC_EMB=0` to disable semantic path:
```bash
export ONT_ENABLE_SEMANTIC_EMB=0
python run_ontogen.py
```

Tests: `tests/test_semantic_fallback.py`

## Roadmap
Planned additions (pending tasks):
- `logging_noise_budget_enable` (T-P1-020)
- `config_drift_detector_enable` (T-P1-024)
- `thread_guard_hardening_enable` (T-P1-023)

---
Поддерживайте документ в актуальном состоянии при добавлении флагов.
