# Сводка реорганизации проекта

## Выполненные изменения

### ✅ Перемещены тесты из корня в `tests/`
Все тесты теперь в одном месте с исправленными импортами:
- `test_ctypes_tokenization_fix.py`
- `test_improved_prompt.py`
- `test_new_prompt.py`
- `test_response_cleaning.py`
- `test_safe_mode_environment_fix.py`
- `test_semantic_memory_system.py`

**Исправления импортов**:
- `from core.* import ...` → `from src.core.* import ...`
- `sys.path.insert(0, 'src')` → удалено (не нужно)

### ✅ Перемещены debug скрипты в `scripts/debug/`
- `debug_chromadb_query.py`
- `debug_embeddings.py`
- `debug_memory_retrieval.py`
- `debug_prompt_issue.py`
- `diagnose_novelty_issue.py`
- `diagnose_prompt.py`
- `diagnose_prompt_structure.py`
- `fix_diagnostics.py`
- `fix_memory.py`

### ✅ Перемещены утилиты памяти в `scripts/`
- `analyze_memory.py`
- `clear_memory.py`
- `memory_analyzer.py`
- `populate_test_memories.py`
- `rebuild_memory_with_embeddings.py`
- `standardize_memory.py`

### ✅ Архивированы экспериментальные файлы в `archive/`
- `repro_chroma_roundtrip.py`
- `diagnostic_fix_check.py`

### ✅ Оставлены в корне (правильно)
- **`run_ontogen.py`** — точка входа
- **`config.py`** — конфигурация
- **`sitecustomize.py`** — Python кастомизация
- **Прокси-модули** (deprecated, для обратной совместимости):
  - `behavior.py`
  - `brain.py`
  - `environment.py`
  - `memory.py`

### ✅ Создана документация
- **`docs/PROJECT_STRUCTURE.md`** — подробное описание структуры проекта
- **`REORGANIZATION_SUMMARY.md`** — эта сводка (в корне)

### ✅ Обновлен `.gitignore`
Добавлена директория `archive/`

## Следующие шаги

### 1. Проверка тестов
Запустите тесты чтобы убедиться, что импорты исправлены корректно:
```bash
pytest tests/test_ctypes_tokenization_fix.py -v
pytest tests/test_improved_prompt.py -v
pytest tests/test_new_prompt.py -v
pytest tests/test_response_cleaning.py -v
pytest tests/test_safe_mode_environment_fix.py -v
pytest tests/test_semantic_memory_system.py -v
```

Или все сразу:
```bash
pytest tests/ -v
```

### 2. Исправление красных тестов
Некоторые тесты могут быть красными из-за:
- Отсутствующих зависимостей (например, `semantic_memory.py`)
- Изменений в API модулей
- Проблем с путями к данным

Проверьте вывод pytest и исправьте по необходимости.

### 3. Обновление README.md ✅
Ссылка на `docs/PROJECT_STRUCTURE.md` добавлена в README.md.

### 4. Миграция оставшихся прямых импортов
Найдите и замените устаревшие импорты:
```bash
# Поиск использования прокси
grep -r "from brain import" tests/
grep -r "from memory import" tests/
grep -r "from environment import" tests/
```

Замените на:
```python
from src.core.brain import Brain
from src.core.memory import Memory
from src.core.environment import World
```

## Преимущества новой структуры

✅ **Все тесты в одном месте** — легче найти и запустить  
✅ **Чистый корень** — только необходимые файлы  
✅ **Организованные скрипты** — debug/tuning/visualize разделены  
✅ **Архив** — старые файлы не мешают, но доступны  
✅ **Документация** — понятная структура для новых разработчиков  

## Проблемы и решения

### Проблема: Тесты не находят модули
**Решение**: Убедитесь, что импорты используют `from src.core.*`

### Проблема: Отсутствует `semantic_memory.py`
**Решение**: Создайте заглушку или реализуйте модуль в `src/core/`

### Проблема: Прокси-модули вызывают DeprecationWarning
**Решение**: Это нормально. Мигрируйте на прямые импорты постепенно.

---

**Дата реорганизации**: 2025-01-XX  
**Статус**: ✅ Завершено, требуется проверка тестов
