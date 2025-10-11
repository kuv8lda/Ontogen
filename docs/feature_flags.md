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
| enable_semantic_emb() | ONT_ENABLE_SEMANTIC_EMB | bool | true | Мастер-флаг semantic path (алиас к параметрам) |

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

## Roadmap
Planned additions (pending tasks):
- `logging_noise_budget_enable` (T-P1-020)
- `config_drift_detector_enable` (T-P1-024)
- `thread_guard_hardening_enable` (T-P1-023)

---
Поддерживайте документ в актуальном состоянии при добавлении флагов.
