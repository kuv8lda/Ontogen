# Unified Metrics Schema (Version 1)

Status: Draft (Iteration A, Task T-P1-010)

## Purpose
Единая атомарная запись шага динамики состояния и параметров генерации для:
- Аналитики (корреляции, визуализации, тренды)
- Диагностики регрессий (before/after дельты ключевых сигналов)
- A/B экспериментов (mapping_version, gen_params subset)
- Будущего обучения/калибровки внутренних сигналов

## Emission
Форматы:
- JSONL: `logs/metrics_state.jsonl` (основной источник, всегда при включении флага)
- CSV:   `logs/metrics_state.csv` (опционально: `ONT_METRICS_UNIFIED_CSV=1`)

Флаг включения: `ONT_METRICS_UNIFIED_ENABLE=1`.

## Row Fields (v1)
| Field | Type | Range / Notes |
|-------|------|---------------|
| ts | string | ISO8601 UTC (ms precision) |
| step | int/null | Счётчик цикла (learning_cycles) или null |
| novelty | float? | [0,1] blended novelty (semantic/TF-IDF) |
| sentiment | float? | [0,1] после нормализации sentiment (rule/HF) — (временно 0..1 изнутри) |
| curiosity | float? | [0,1] текущая curiosity |
| surprise | float? | [0,1] нормализованный surprisal (SurprisePort план) |
| trust | float? | [0,1] |
| valence | float? | [0,1] |
| arousal | float? | [0,1] |
| mood | float? | [0,1] |
| dopamine_spike | float? | [0,1] краткосрочный усиленный сигнал награды |
| prediction_error | float? | [0,1] (временно = surprise; будет разведено позже) |
| mapping_version | string? | 'v1' / 'v2' (генеративное отображение) |
| gen_params | object? | Подмножество: temperature, top_p, top_k, presence_penalty, frequency_penalty |
| state_before | object? | {trust,valence,curiosity,mood} snapshot до апдейта |
| state_after | object? | {trust,valence,curiosity,mood} snapshot после апдейта |
| metrics_schema_version | int | 1 |

Все нормализуемые поля клампятся в [0,1]. Некорректные значения → null.

## Invariants
1. `0.0 <= field <= 1.0` для всех нормализованных полей.
2. Если `state_before` присутствует — те же ключи должны присутствовать в `state_after`.
3. `metrics_schema_version` монотонно возрастает только при несовместимых изменениях.

## Versioning Policy
- MAJOR (2,3,..): несовместимые изменения (удаление/переименование ключей).
- MINOR (1.x): добавление новых полей (допустимо без нарушения парсинга).
- PATCH (1.0.x): корректировки описания/semantics без изменения структуры.

## Error Handling
- Ошибки записи строки → warning `metrics.unified.emit_error` (сторонние системы не падают).
- Частичные поля допускаются, отсутствующие поля = null / отсутствуют.

## Future Extensions (Planned)
| Candidate | Rationale |
|-----------|-----------|
| latency_ms | Времена (end-start) шага для performance regression |
| source_tags | Источники новизны / intent / sentiment для анализа вкладов |
| intrinsic_reward | Выделить отдельно от dopamine_spike |
| prediction_error_split | Отдельно хранить surprise и model prediction delta |
| clamp_counts | Счётчики срабатываний clamp по ключам |

## Parsing Guidance
Пример Python-парсинга JSONL:
```python
import json
rows=[]
with open('logs/metrics_state.jsonl','r',encoding='utf-8') as f:
    for line in f:
        try:
            rows.append(json.loads(line))
        except Exception:
            pass
```

## Backfill & Migration
- Dual-write со старыми CSV не требуется после стабилизации v1 (отключение legacy CSV уже по умолчанию).
- Прежние визуализации должны адаптироваться к JSONL; временно допускается адаптер CSV->Unified.

---
Документ будет обновлён при добавлении SurprisePort и отделении prediction_error.
