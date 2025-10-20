# Memory Resource Guard (T-P1-019)

## Обзор

Memory Resource Guard — это механизм мониторинга роста TF-IDF матрицы в памяти системы. При превышении порога размера матрицы автоматически логируется предупреждение с рекомендациями по оптимизации параметров.

## Компоненты

### Модуль: `src/core/memory_resource_guard.py`

#### Функция `check_tfidf_matrix_size()`

Проверяет размер TF-IDF матрицы и возвращает детальную информацию.

**Параметры:**
- `tfidf_matrix`: scipy sparse matrix или None
- `tfidf_ids`: список ID документов в индексе
- `threshold`: порог product(features × docs) для предупреждения (default: 1,000,000)

**Возвращает:**
```python
{
    'exceeded': bool,      # Превышен ли порог
    'product': int,        # docs × features
    'docs': int,           # Количество документов
    'features': int,       # Количество признаков
    'recommendation': str  # Рекомендация (если exceeded=True)
}
```

#### Функция `emit_tfidf_trim_suggestion()`

Проверяет TF-IDF матрицу экземпляра Memory и логирует событие `memory.tfidf.trim.suggest` при превышении порога.

**Параметры:**
- `memory_instance`: экземпляр Memory с атрибутами `_tfidf_matrix` и `_tfidf_ids`

**Поведение:**
- Читает порог из `config.MEMORY_TFIDF_TRIM_THRESHOLD` (default: 1,000,000)
- При превышении логирует структурированное событие через `logging_bootstrap`
- Fallback на стандартный logger при недоступности структурированного логирования
- Все ошибки подавляются (fail-soft)

## Интеграция

Guard автоматически вызывается после каждого успешного rebuild TF-IDF индекса в `Memory._build_tfidf_index()`.

## Конфигурация

### Переменная окружения

```bash
ONT_MEMORY_TFIDF_TRIM_THRESHOLD=1000000
```

### Config параметр

```python
MEMORY_TFIDF_TRIM_THRESHOLD = int(os.getenv('ONT_MEMORY_TFIDF_TRIM_THRESHOLD', '1000000'))
```

## Пример события

При превышении порога логируется:

```json
{
  "level": "WARNING",
  "msg": "memory.tfidf.trim.suggest",
  "docs": 10000,
  "features": 5000,
  "product": 50000000,
  "threshold": 1000000,
  "recommendation": "TF-IDF matrix large: 10000 docs × 5000 features = 50,000,000. Consider: MEMORY_TFIDF_MAX_DOCS=5000, MEMORY_TFIDF_MAX_FEATURES=2048"
}
```

## Рекомендации

При получении предупреждения рассмотрите:

1. **Ограничение документов:**
   ```bash
   ONT_MEMORY_TFIDF_MAX_DOCS=5000
   ```
   Использует только последние N документов для TF-IDF индекса.

2. **Ограничение признаков:**
   ```bash
   ONT_MEMORY_TFIDF_MAX_FEATURES=2048
   ```
   Ограничивает размер словаря TF-IDF.

3. **Увеличение порога:**
   ```bash
   ONT_MEMORY_TFIDF_TRIM_THRESHOLD=10000000
   ```
   Если система имеет достаточно ресурсов.

## Тестирование

### Unit тесты: `tests/test_memory_resource_guard.py`

- `test_check_tfidf_matrix_size_none` — обработка отсутствующей матрицы
- `test_check_tfidf_matrix_size_small` — матрица ниже порога
- `test_check_tfidf_matrix_size_large` — матрица выше порога
- `test_emit_tfidf_trim_suggestion_no_matrix` — emit без матрицы
- `test_emit_tfidf_trim_suggestion_small_matrix` — emit с маленькой матрицей
- `test_emit_tfidf_trim_suggestion_large_matrix` — emit с большой матрицей (проверка логирования)

### Integration тесты: `tests/test_memory_resource_guard_integration.py`

- `test_resource_guard_integration_small_matrix` — реальная Memory с малым числом документов
- `test_resource_guard_integration_threshold_config` — проверка чтения порога из config

## Производительность

- Overhead: минимальный (~0.1ms на проверку)
- Вызывается только после успешного rebuild (не в hot path)
- Все операции fail-soft (не влияют на стабильность системы)

## История

- **2025-01-20**: Реализация T-P1-019 (Iteration A)
- Интеграция в Memory._build_tfidf_index()
- Добавлен параметр MEMORY_TFIDF_TRIM_THRESHOLD в config.py
- 8 тестов (6 unit + 2 integration)
