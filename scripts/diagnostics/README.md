# Memory Diagnostics — Ontogen

## ✅ Активный инструмент

### `memory_diagnostics.py` — Унифицированный CLI

**Назначение**: Единая точка входа для всех memory diagnostics  
**Статус**: ✅ ACTIVE (основной инструмент)

#### Команды:

```bash
# Краткая сводка (количество записей по коллекциям)
python scripts/diagnostics/memory_diagnostics.py summary

# Детальный отчёт (типы, speakers, статистика контента)
python scripts/diagnostics/memory_diagnostics.py detailed

# Рекомендации по улучшению
python scripts/diagnostics/memory_diagnostics.py suggest
```

#### Опции:

```bash
# Использовать другую БД
python scripts/diagnostics/memory_diagnostics.py summary --db /path/to/db
```

---

## 📦 Архивированные скрипты

Следующие скрипты **перемещены в archive** (функционал интегрирован в `memory_diagnostics.py`):

### ~~`detailed_memory_analysis.py`~~ → ARCHIVED
**Замена**: `memory_diagnostics.py detailed`

### ~~`memory_debug_analysis.py`~~ → ARCHIVED
**Замена**: `memory_diagnostics.py detailed`

### ~~`simple_inspect.py`~~ → ARCHIVED
**Замена**: `memory_diagnostics.py summary`

### ~~`check_memory_import.py`~~ → ARCHIVED
**Замена**: Прямой импорт `from src.core.memory import Memory`

---

## 🔗 Связанные инструменты

### Для глубокой отладки:
- `scripts/debug/debug_chromadb_query.py` — отладка ChromaDB API
- `scripts/debug/debug_memory_retrieval.py` — отладка retrieval механизма
- `scripts/debug/fix_memory.py` — исправление повреждённой памяти

### Для анализа:
- `scripts/analyze_memory.py` — анализ паттернов в памяти
- `scripts/snapshot_memory.py` — создание snapshot для тестов

---

## 📋 Миграция со старых скриптов

Если вы использовали старые скрипты, вот таблица замены:

| Старый скрипт | Новая команда |
|---------------|---------------|
| `detailed_memory_analysis.py` | `memory_diagnostics.py detailed` |
| `memory_debug_analysis.py` | `memory_diagnostics.py detailed` |
| `simple_inspect.py` | `memory_diagnostics.py summary` |
| `check_memory_import.py` | Прямой импорт из `src.core.memory` |

---

## 🎯 Типичные сценарии использования

### 1. Быстрая проверка состояния памяти
```bash
python scripts/diagnostics/memory_diagnostics.py summary
```

### 2. Поиск проблем (дубликаты, короткие записи)
```bash
python scripts/diagnostics/memory_diagnostics.py detailed
```

### 3. Получение рекомендаций
```bash
python scripts/diagnostics/memory_diagnostics.py suggest
```

### 4. Глубокая отладка (если detailed недостаточно)
```bash
python scripts/debug/debug_chromadb_query.py
python scripts/debug/debug_memory_retrieval.py
```

---

**Последнее обновление**: 2025-01-20  
**Рекомендация**: Используйте `memory_diagnostics.py` для всех routine проверок.
