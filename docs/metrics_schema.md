# Unified Metrics Schema v1 (T-P1-010)

## Обзор

Unified Metrics Emitter предоставляет атомарную запись состояния системы на каждом шаге в структурированном формате JSONL (+ опционально CSV).

## Формат вывода

### JSONL (основной)
- Файл: `logs/metrics_state.jsonl`
- Формат: newline-delimited JSON
- Кодировка: UTF-8
- Режим: append-only

### CSV (опциональный)
- Файл: `logs/metrics_state.csv`
- Включается флагом: `ONT_METRICS_UNIFIED_CSV=1`
- Содержит подмножество полей (без вложенных объектов)

## Schema Version 1

### Обязательные поля

| Поле | Тип | Описание | Инварианты |
|------|-----|----------|------------|
| `ts` | string | ISO8601 timestamp (UTC) с миллисекундами | Формат: `YYYY-MM-DDTHH:MM:SS.sssZ` |
| `step` | int\|null | Номер шага в текущей сессии | ≥ 0 или null |
| `metrics_schema_version` | int | Версия схемы метрик | Текущая: 1 |

### Нормализованные метрики состояния

Все поля типа `float|null`, диапазон `[0.0, 1.0]`:

| Поле | Описание | Источник |
|------|----------|----------|
| `novelty` | Новизна входа (TF-IDF + semantic blend) | Memory.get_novelty() |
| `sentiment` | Sentiment score (normalized) | SentimentPort |
| `curiosity` | Уровень любопытства | internal_state['curiosity'] |
| `surprise` | Уровень удивления | SurprisePort (если включён) |
| `trust` | Уровень доверия | internal_state['trust'] |
| `valence` | Эмоциональная валентность | internal_state['valence'] |
| `arousal` | Уровень возбуждения | internal_state['arousal'] |
| `mood` | Настроение (долгосрочное) | internal_state['mood'] |
| `dopamine_spike` | Дофаминовый всплеск | Вычисляется из новизны/сюрприза |
| `prediction_error` | Ошибка предсказания | SurprisePort.prediction_error |

**Обработка значений:**
- Значения вне `[0, 1]` автоматически клэмпятся
- Невалидные значения (не-числа) → `null`
- Отсутствующие значения → `null`

### Метаданные генерации

| Поле | Тип | Описание |
|------|-----|----------|
| `mapping_version` | string\|null | Версия mapping функции ('v1', 'v2') |
| `gen_params` | object\|null | Подмножество параметров генерации |

**gen_params subset:**
- `temperature`: float
- `top_p`: float
- `top_k`: int
- `presence_penalty`: float
- `frequency_penalty`: float

Другие параметры не включаются для компактности.

### State snapshots

| Поле | Тип | Описание |
|------|-----|----------|
| `state_before` | object\|null | Состояние до применения динамики |
| `state_after` | object\|null | Состояние после применения динамики |

**Минимальный subset в snapshots:**
- `trust`: float
- `valence`: float
- `curiosity`: float
- `mood`: float

Другие поля internal_state не включаются.

## Пример записи

```json
{
  "ts": "2025-01-20T15:30:45.123Z",
  "step": 42,
  "metrics_schema_version": 1,
  "novelty": 0.73,
  "sentiment": 0.62,
  "curiosity": 0.81,
  "surprise": 0.45,
  "trust": 0.68,
  "valence": 0.55,
  "arousal": 0.42,
  "mood": 0.59,
  "dopamine_spike": 0.12,
  "prediction_error": 0.38,
  "mapping_version": "v2",
  "gen_params": {
    "temperature": 0.7,
    "top_p": 0.9,
    "top_k": 50
  },
  "state_before": {
    "trust": 0.65,
    "valence": 0.52,
    "curiosity": 0.78,
    "mood": 0.58
  },
  "state_after": {
    "trust": 0.68,
    "valence": 0.55,
    "curiosity": 0.81,
    "mood": 0.59
  }
}
```

## Инварианты и валидация

### Обязательные инварианты

1. **Schema version:** Всегда присутствует, целое число ≥ 1
2. **Timestamp:** Всегда присутствует, валидный ISO8601
3. **Normalized fields:** Если не null, то в диапазоне [0.0, 1.0]
4. **State snapshots:** Если присутствуют, содержат только {trust, valence, curiosity, mood}
5. **Gen params:** Если присутствует, содержит только разрешённый subset

### Fail-soft поведение

- Ошибки при emit логируются но не прерывают выполнение
- Невалидные значения заменяются на null
- Отсутствие файловой системы → silent skip

## Конфигурация

### Переменные окружения

```bash
# Включить unified metrics
ONT_METRICS_UNIFIED_ENABLE=1

# Дополнительно включить CSV вывод
ONT_METRICS_UNIFIED_CSV=1
```

### Программное использование

```python
from src.core.metrics_emitter import MetricsEmitter

emitter = MetricsEmitter(
    base_dir='logs',
    enabled=True,
    csv_enabled=False
)

emitter.emit(
    step=1,
    novelty=0.5,
    sentiment=0.6,
    curiosity=0.7,
    surprise=0.4,
    trust=0.65,
    valence=0.55,
    arousal=0.45,
    mood=0.60,
    dopamine_spike=0.1,
    mapping_version='v2',
    prediction_error=0.35,
    gen_params={'temperature': 0.7, 'top_p': 0.9},
    state_before={'trust': 0.6, 'valence': 0.5, 'curiosity': 0.65, 'mood': 0.58},
    state_after={'trust': 0.65, 'valence': 0.55, 'curiosity': 0.7, 'mood': 0.60}
)

emitter.close()
```

## Schema Evolution Policy

### Versioning (semver-like)

- **MAJOR:** Breaking changes (удаление полей, изменение типов)
- **MINOR:** Обратно-совместимые добавления (новые опциональные поля)
- **PATCH:** Документация/форматирование

### Текущая версия: 1

Первая стабильная схема (Iteration A).

### Планируемые расширения (v2+)

- Добавление `surprise_reason` (string)
- Добавление `intent` (string)
- Расширение state snapshots (arousal, dopamine_spike)
- Добавление `context_length` (int)

## Использование в анализе

### Чтение JSONL

```python
import json

with open('logs/metrics_state.jsonl', 'r', encoding='utf-8') as f:
    for line in f:
        row = json.loads(line)
        if row['metrics_schema_version'] == 1:
            # Обработка v1 schema
            print(f"Step {row['step']}: novelty={row['novelty']}")
```

### Pandas DataFrame

```python
import pandas as pd
import json

rows = []
with open('logs/metrics_state.jsonl', 'r', encoding='utf-8') as f:
    for line in f:
        rows.append(json.loads(line))

df = pd.DataFrame(rows)
df['ts'] = pd.to_datetime(df['ts'])
```

## Тестирование

### Unit тесты

- `test_metrics_emitter.py` — базовые тесты
- `test_metrics_emitter_validation.py` — валидация диапазонов и инвариантов

### Проверяемые инварианты

- Клэмпинг нормализованных полей в [0,1]
- Обработка невалидных значений → null
- Присутствие всех нормализованных ключей
- Минимальный subset в state snapshots
- Subset gen_params
- CSV создаётся только при csv_enabled=True
- Множественные emit добавляются (append)

## История

- **2025-01-20**: Schema v1 (T-P1-010, Iteration A)
- Реализован MetricsEmitter с buffer + flush
- JSONL + опциональный CSV
- 13 тестов (4 базовых + 9 валидации)
- Документация metrics_schema.md

## См. также

- `src/core/metrics_emitter.py` — реализация
- `docs/metrics_deprecation.md` — план вывода legacy CSV
- `docs/metrics_events.md` — схема событий генерации
