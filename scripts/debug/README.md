# Debug Scripts — Ontogen

Набор отладочных скриптов для диагностики компонентов системы.

## 🔍 Скрипты диагностики памяти

### `debug_chromadb_query.py`
**Назначение**: Отладка ChromaDB query API  
**Использование**: `python scripts/debug/debug_chromadb_query.py`  
**Проверяет**:
- Работоспособность collection.query()
- Причины fallback к get()
- Наличие embeddings в коллекции
- Метаданные коллекции

**Когда использовать**: При проблемах с поиском в памяти, пустых результатах query.

---

### `debug_memory_retrieval.py`
**Назначение**: Детальная отладка механизма retrieval  
**Использование**: `python scripts/debug/debug_memory_retrieval.py`  
**Проверяет**:
- Полный цикл retrieval (query → results → context)
- TF-IDF vs semantic пути
- Фильтрацию и ранжирование результатов

**Когда использовать**: При некорректном контексте в промптах, неожиданных результатах поиска.

---

### `debug_embeddings.py`
**Назначение**: Проверка semantic embeddings  
**Использование**: `python scripts/debug/debug_embeddings.py`  
**Проверяет**:
- Доступность embedding provider
- Размерность векторов
- Качество embeddings (similarity тесты)

**Когда использовать**: При ошибках semantic пути, деградации новизны.

---

### `fix_memory.py`
**Назначение**: Исправление повреждённой памяти  
**Использование**: `python scripts/debug/fix_memory.py`  
**Действия**:
- Удаление дубликатов
- Стандартизация метаданных
- Восстановление индексов

**⚠️ ВНИМАНИЕ**: Создаёт backup перед изменениями.

---

### `fix_diagnostics.py`
**Назначение**: Исправление диагностических данных  
**Использование**: `python scripts/debug/fix_diagnostics.py`  
**Действия**:
- Валидация структуры логов
- Исправление некорректных записей

---

## 🔍 Скрипты диагностики промптов

### `diagnose_prompt.py`
**Назначение**: Полная диагностика prompt generation  
**Использование**: `python scripts/debug/diagnose_prompt.py`  
**Проверяет**:
- Структуру промпта (system/context/user)
- Длину токенов
- Наличие всех компонентов

**Когда использовать**: При некорректных ответах модели, обрезанных промптах.

---

### `diagnose_prompt_structure.py`
**Назначение**: Анализ структуры промпта  
**Использование**: `python scripts/debug/diagnose_prompt_structure.py`  
**Проверяет**:
- Соотношение частей промпта
- Баланс context/instruction
- Форматирование

**Когда использовать**: При оптимизации промптов, анализе качества контекста.

---

### `debug_prompt_issue.py`
**Назначение**: Быстрая диагностика конкретной проблемы  
**Использование**: `python scripts/debug/debug_prompt_issue.py`  
**Проверяет**:
- Специфичные паттерны ошибок
- Edge cases в prompt builder

**Когда использовать**: При воспроизведении конкретного бага.

---

## 🔍 Скрипты диагностики новизны

### `diagnose_novelty_issue.py`
**Назначение**: Отладка вычисления новизны  
**Использование**: `python scripts/debug/diagnose_novelty_issue.py`  
**Проверяет**:
- TF-IDF vs semantic пути
- Blending коэффициент (SEMANTIC_NOVELTY_ALPHA)
- Причины низкой/высокой новизны
- Heuristics (overlap, repeat suppression)

**Когда использовать**: При застревании новизны на одном уровне, неожиданных значениях.

---

## 📋 Рекомендации по использованию

### Типичный workflow диагностики:

1. **Проблема с памятью**:
   ```bash
   python scripts/debug/debug_chromadb_query.py
   python scripts/debug/debug_memory_retrieval.py
   ```

2. **Проблема с промптами**:
   ```bash
   python scripts/debug/diagnose_prompt.py
   python scripts/debug/diagnose_prompt_structure.py
   ```

3. **Проблема с новизной**:
   ```bash
   python scripts/debug/diagnose_novelty_issue.py
   python scripts/debug/debug_embeddings.py
   ```

4. **Исправление данных** (после backup):
   ```bash
   python scripts/debug/fix_memory.py
   ```

---

## 🔗 См. также

- `scripts/diagnostics/memory_diagnostics.py` — унифицированный CLI для memory diagnostics
- `docs/novelty_heuristics.md` — документация по вычислению новизны
- `docs/DEAD_CODE_AUDIT.md` — аудит неиспользуемого кода

---

**Последнее обновление**: 2025-01-20  
**Статус**: Активные скрипты (используются в октябре 2025)
