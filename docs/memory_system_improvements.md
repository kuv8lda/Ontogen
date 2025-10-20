# Улучшения системы памяти Онтогена

## Обзор изменений

Данный документ описывает три ключевых улучшения системы памяти и внутреннего состояния Онтогена.

## 1. Семантическая система памяти

### Проблема
Онтоген копировал готовые фразы из воспоминаний вместо их творческого использования. Например:
```
memory_context = "Я почувствовал радость, когда воспитатель похвалил..."
```
→ Модель копировала текст буквально

### Решение
Внедрена семантическая система памяти (`SemanticMemoryAnalyzer`), которая:

1. **Извлекает эмоциональный контекст** вместо буквального текста
2. **Создаёт ассоциации** между концепциями
3. **Влияет на параметры генерации** через эмоциональный тон и уверенность

### Пример работы

**Было:**
```python
memory_context = "Я почувствовал радость, когда воспитатель похвалил меня"
# → Модель копирует: "Я почувствовал радость..."
```

**Стало:**
```python
memory_influence = {
    "emotions": ["радость", "гордость"],
    "themes": ["похвала", "обучение"],
    "associations": ["воспитатель→доверие"],
    "emotional_tone": 0.7,  # Позитивный
    "confidence_boost": 0.6
}

formatted_context = "Ты чувствуешь положительное влияние прошлого опыта. 
                     Твой опыт дает тебе уверенность в ответах."
# → Модель использует эмоциональный контекст, а не копирует текст
```

### Компоненты

#### `MemoryInfluence` (dataclass)
```python
@dataclass
class MemoryInfluence:
    emotional_tone: float        # -1.0 (грустное) до 1.0 (радостное)
    confidence_boost: float      # 0.0 до 1.0
    curiosity_level: float       # 0.0 до 1.0
    themes: List[str]            # основные темы
    associations: List[str]      # ключевые ассоциации
    mood_keywords: List[str]     # слова для стиля ответа
```

#### `SemanticMemoryAnalyzer`
Основные методы:
- `analyze_memory(text, metadata)` - анализ одного воспоминания
- `create_semantic_context(memories)` - создание влияния из списка воспоминаний
- `format_memory_influence(influence)` - форматирование для промпта

### Интеграция

В `OntogenSystem.retrieve_memories_and_build_semantic_context()`:
```python
# Получаем релевантные воспоминания
relevant_memories = self.memory.retrieve_memories(query_text, n_results=3)

# Создаём семантический анализатор
analyzer = SemanticMemoryAnalyzer()

# Получаем влияние памяти
memory_influence = analyzer.create_semantic_context(memory_data)

# Форматируем для промпта
context = analyzer.format_memory_influence(memory_influence)
```

### Тестирование

Созданы тесты в `tests/test_semantic_memory_integration.py`:
- `test_semantic_analyzer_creates_influence` - проверка создания влияния
- `test_semantic_context_not_literal_copy` - проверка отсутствия буквального копирования
- `test_emotional_tone_calculation` - проверка вычисления эмоционального тона
- `test_associations_extraction` - проверка извлечения ассоциаций
- `test_confidence_boost_from_experience` - проверка повышения уверенности

## 2. Динамическое переключение focus

### Проблема
`focus` всегда оставался на `self`, не переключаясь динамически между:
- `caretaker` - фокус на воспитателе
- `self` - фокус на внутренних размышлениях
- `environment` - фокус на окружении

### Решение
Внедрена динамическая логика переключения focus на основе:
1. **Контекста наблюдения** (ключевые слова)
2. **Внутреннего состояния** (curiosity, arousal)

### Логика переключения

```python
# Focus на caretaker при обращении воспитателя
if "воспитатель говорит:" in observation.lower():
    self.internal_state["focus"] = "caretaker"

# Focus на environment при исследовании
elif any(word in obs_lower for word in ['вижу', 'наблюдаю', 'комната', 'предмет']):
    if self.internal_state.get('curiosity', 0.5) > 0.6:
        self.internal_state["focus"] = "environment"

# Focus на self при рефлексии или низком возбуждении
elif any(word in obs_lower for word in ['чувствую', 'думаю', 'размышляю']):
    self.internal_state["focus"] = "self"
elif self.internal_state.get('arousal', 0.3) < 0.3:
    self.internal_state["focus"] = "self"
```

### Примеры

| Ситуация | Условие | Focus |
|----------|---------|-------|
| Воспитатель обращается | "воспитатель говорит:" | `caretaker` |
| Исследование окружения | "вижу предмет" + curiosity > 0.6 | `environment` |
| Внутренняя рефлексия | "думаю о смысле" | `self` |
| Низкое возбуждение | arousal < 0.3 | `self` |

### Тестирование

Созданы тесты в `tests/test_dynamic_focus.py`:
- `test_focus_switches_to_caretaker` - переключение на воспитателя
- `test_focus_switches_to_environment` - переключение на окружение
- `test_focus_switches_to_self` - переключение на себя
- `test_focus_maintains_on_low_arousal` - сохранение при низком возбуждении

## 3. Стандартизация метаданных ChromaDB

### Проблема
Метаданные в ChromaDB имели несогласованную структуру:
- Чётные ID (воспитатель): 6 строк метаданных
- Нечётные ID (агент): 7 строк метаданных
- Различный порядок полей

### Решение
Внедрена унифицированная структура метаданных для всех записей.

### Унифицированная структура

```python
{
    # Обязательные поля (всегда присутствуют)
    "timestamp": str,      # ISO формат, например "2025-01-19T10:30:00"
    "type": str,          # perception/response/dialogue/action_result/learning/reflection
    "importance": str,    # "0.0" - "1.0" (строка для совместимости)
    "speaker": str,       # ontogen/caretaker/world
    
    # Опциональные поля (добавляются при необходимости)
    "emotional_context": str,  # calm/excited/curious/etc
    "lesson_type": str,        # positive_causality/negative_causality/insight
    "sha1": str                # хэш для дедупликации
}
```

### Допустимые значения

#### `type`
- `perception` - восприятие окружения
- `response` - ответ Онтогена
- `dialogue` - реплика воспитателя
- `action_result` - результат действия
- `learning` - извлечённый урок
- `reflection` - рефлексия/инсайт
- `safe_reflection` - рефлексия в безопасном режиме

#### `speaker`
- `ontogen` - сам агент
- `caretaker` - воспитатель
- `world` - окружение/система

#### `importance`
- Строка от `"0.0"` до `"1.0"`
- Указывает важность воспоминания

### Утилита стандартизации

Создан скрипт `scripts/standardize_chromadb_metadata.py`:

```bash
# Проверить текущее состояние
python scripts/standardize_chromadb_metadata.py --verify

# Создать резервную копию и стандартизировать
python scripts/standardize_chromadb_metadata.py --backup

# Только стандартизировать
python scripts/standardize_chromadb_metadata.py
```

### Функции утилиты

1. **`standardize_metadata_structure()`**
   - Читает все записи из ChromaDB
   - Преобразует метаданные в унифицированную структуру
   - Обновляет записи батчем
   - Выводит статистику

2. **`verify_standardization()`**
   - Проверяет наличие обязательных полей
   - Проверяет типы значений
   - Выводит список проблем

### Пример использования

```python
from src.core.memory import Memory

memory = Memory()

# Добавление с унифицированными метаданными
memory.add_memory("Текст воспоминания", {
    "type": "dialogue",
    "importance": "0.9",
    "speaker": "caretaker"
})

# Опциональные поля добавляются при необходимости
memory.add_memory("Инсайт", {
    "type": "reflection",
    "importance": "0.9",
    "speaker": "ontogen",
    "lesson_type": "insight",
    "emotional_context": "calm"
})
```

### Тестирование

Созданы тесты в `tests/test_metadata_standardization.py`:
- `test_metadata_structure_is_consistent` - проверка единой структуры
- `test_metadata_speaker_values` - проверка допустимых значений speaker
- `test_metadata_type_values` - проверка допустимых значений type
- `test_metadata_importance_format` - проверка формата importance
- `test_optional_fields_presence` - проверка опциональных полей

## Миграция существующих данных

### Шаг 1: Резервное копирование
```bash
python scripts/standardize_chromadb_metadata.py --backup
```

### Шаг 2: Стандартизация
```bash
python scripts/standardize_chromadb_metadata.py
```

### Шаг 3: Проверка
```bash
python scripts/standardize_chromadb_metadata.py --verify
```

### Шаг 4: Запуск тестов
```bash
pytest tests/test_metadata_standardization.py -v
pytest tests/test_semantic_memory_integration.py -v
pytest tests/test_dynamic_focus.py -v
```

## Обратная совместимость

Все изменения обратно совместимы:

1. **Семантическая память**: Fallback на старую логику при ошибках
2. **Focus**: Инициализируется по умолчанию если отсутствует
3. **Метаданные**: Старые записи автоматически дополняются обязательными полями

## Производительность

- **Семантический анализ**: ~10-50ms на запрос (зависит от числа воспоминаний)
- **Focus переключение**: <1ms (простые условия)
- **Стандартизация метаданных**: ~100-500ms на 1000 записей (одноразовая операция)

## Будущие улучшения

1. **Семантическая память**:
   - Добавить ML-модель для анализа эмоций
   - Расширить набор ассоциаций
   - Добавить временной контекст

2. **Focus**:
   - Добавить плавные переходы между состояниями
   - Учитывать историю переключений
   - Добавить приоритеты focus

3. **Метаданные**:
   - Добавить версионирование схемы
   - Автоматическая миграция при обновлениях
   - Валидация при добавлении записей

## Ссылки

- [План трансформации памяти](memory_transformation_plan.md)
- [Семантическая память](../src/core/semantic_memory.py)
- [Утилита стандартизации](../scripts/standardize_chromadb_metadata.py)
- [Тесты семантической памяти](../tests/test_semantic_memory_integration.py)
- [Тесты focus](../tests/test_dynamic_focus.py)
- [Тесты метаданных](../tests/test_metadata_standardization.py)
