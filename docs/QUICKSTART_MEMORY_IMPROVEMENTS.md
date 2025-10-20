# Быстрый старт: Улучшения системы памяти

## Что было сделано

✅ **Семантическая система памяти** - воспоминания используются для создания эмоционального контекста, а не копируются буквально

✅ **Динамическое переключение focus** - focus теперь переключается между `caretaker`, `self` и `environment` на основе контекста

✅ **Стандартизация метаданных ChromaDB** - унифицированная структура метаданных для всех записей

## Быстрая проверка

### 1. Запуск тестов

```bash
# Тесты семантической памяти
pytest tests/test_semantic_memory_integration.py -v

# Тесты динамического focus
pytest tests/test_dynamic_focus.py -v

# Тесты стандартизации метаданных
pytest tests/test_metadata_standardization.py -v

# Все новые тесты сразу
pytest tests/test_semantic_memory_integration.py tests/test_dynamic_focus.py tests/test_metadata_standardization.py -v
```

### 2. Стандартизация существующих данных

```bash
# Шаг 1: Создать резервную копию
python scripts/standardize_chromadb_metadata.py --backup

# Шаг 2: Стандартизировать метаданные
python scripts/standardize_chromadb_metadata.py

# Шаг 3: Проверить результат
python scripts/standardize_chromadb_metadata.py --verify
```

### 3. Проверка в работе

```bash
# Запустить Онтогена
python run_ontogen.py
```

Теперь вы можете наблюдать:

1. **Семантическую память в действии**:
   - Онтоген не копирует фразы из воспоминаний
   - Использует эмоциональный контекст для ответов
   - Проявляет уверенность на основе опыта

2. **Динамический focus**:
   ```
   Воспитатель: Привет!
   → focus = "caretaker"
   
   Онтоген: Вижу интересный предмет на столе
   → focus = "environment" (если curiosity > 0.6)
   
   Онтоген: Думаю о смысле существования
   → focus = "self"
   ```

3. **Стандартизированные метаданные**:
   - Все записи имеют единую структуру
   - Легко фильтровать по speaker, type, importance

## Примеры использования

### Семантическая память

```python
from src.core.semantic_memory import SemanticMemoryAnalyzer

analyzer = SemanticMemoryAnalyzer()

# Анализ воспоминаний
memories = [
    ("Воспитатель похвалил меня", {"importance": 0.8}),
    ("Я исследовал новый предмет", {"importance": 0.7})
]

influence = analyzer.create_semantic_context(memories)

print(f"Эмоциональный тон: {influence.emotional_tone}")
print(f"Уверенность: {influence.confidence_boost}")
print(f"Темы: {influence.themes}")
print(f"Ассоциации: {influence.associations}")
```

### Динамический focus

```python
from src.core.core import OntogenSystem

system = OntogenSystem()

# Focus автоматически переключается
system._update_internal_state("Воспитатель говорит: Привет!", "", {})
print(system.internal_state["focus"])  # "caretaker"

system._update_internal_state("Вижу интересный предмет", "", {})
print(system.internal_state["focus"])  # "environment" (если curiosity > 0.6)
```

### Стандартизированные метаданные

```python
from src.core.memory import Memory

memory = Memory()

# Добавление с унифицированными метаданными
memory.add_memory("Текст", {
    "type": "dialogue",
    "importance": "0.9",
    "speaker": "caretaker"
})

# Поиск по метаданным
memories = memory.retrieve_memories(
    query_text="привет",
    where={"speaker": "caretaker"}
)
```

## Проверка работы

### 1. Семантическая память работает?

Запустите Онтогена и проверьте:
- ❌ Онтоген НЕ должен копировать фразы типа "Я почувствовал радость..."
- ✅ Онтоген должен использовать эмоциональный контекст в ответах
- ✅ Ответы должны быть оригинальными, но учитывать прошлый опыт

### 2. Focus переключается?

Проверьте в логах или через `/state`:
```
Воспитатель: /state
focus: caretaker  # После обращения воспитателя

Воспитатель: Что ты видишь?
focus: environment  # При исследовании окружения

Воспитатель: /state
focus: self  # При низком возбуждении или рефлексии
```

### 3. Метаданные стандартизированы?

```bash
python scripts/standardize_chromadb_metadata.py --verify
```

Должно вывести:
```
✓ Все метаданные имеют стандартизированную структуру
```

## Отладка

### Проблема: Тесты не проходят

```bash
# Проверьте зависимости
pip install -e .

# Запустите тесты с подробным выводом
pytest tests/test_semantic_memory_integration.py -v -s
```

### Проблема: Семантическая память не работает

Проверьте логи:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

Должны быть сообщения:
```
semantic_memory.context associations=... themes=... tone=...
```

### Проблема: Focus не переключается

Проверьте внутреннее состояние:
```
Воспитатель: /state
```

Убедитесь, что:
- `curiosity` достаточно высокий для `environment`
- `arousal` достаточно низкий для `self`

### Проблема: Метаданные не стандартизируются

```bash
# Проверьте права доступа к базе данных
ls -la data/memory_db/

# Создайте резервную копию вручную
cp -r data/memory_db memory_backups/manual_backup_$(date +%Y%m%d_%H%M%S)

# Попробуйте снова
python scripts/standardize_chromadb_metadata.py
```

## Дополнительная информация

Подробная документация: [docs/memory_system_improvements.md](docs/memory_system_improvements.md)

## Обратная связь

Если вы обнаружили проблемы или у вас есть предложения:
1. Проверьте логи в `logs/ontogen.log`
2. Запустите тесты с флагом `-v -s` для подробного вывода
3. Создайте issue с описанием проблемы и логами
