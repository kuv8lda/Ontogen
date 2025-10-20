# Структура проекта Ontogen

> **Навигация**: См. также [SETUP.md](SETUP.md) для установки, [TODO.md](TODO.md) для текущих задач, [roadmap_phase1.md](roadmap_phase1.md) для планов развития.

## Корневые файлы

### Основные
- **`run_ontogen.py`** — точка входа, запуск системы
- **`config.py`** — конфигурация проекта
- **`sitecustomize.py`** — кастомизация Python окружения

### Прокси-модули (deprecated, для обратной совместимости)
- **`behavior.py`** → `src.core.behavior`
- **`brain.py`** → `src.core.brain`
- **`environment.py`** → `src.core.environment`
- **`memory.py`** → `src.core.memory`

⚠️ **Не добавляйте новую логику в прокси!** Используйте прямые импорты из `src.core.*`

## Директории

### `src/core/` — Основная логика

> **Архитектура**: См. [perception_to_generation.md](perception_to_generation.md) и [hexagonal_phase0_audit.md](hexagonal_phase0_audit.md)
Ядро системы Ontogen:
- **`core.py`** — главный класс `OntogenSystem`
- **`brain.py`** / **`saiga_backend.py`** — генерация текста
- **`memory.py`** — долговременная память (ChromaDB + TF-IDF/semantic)
- **`environment.py`** — симуляция мира
- **`behavior.py`** — управление поведением
- **Порты**: `surprise_port.py`, `sentiment_port.py`, `metrics_emitter.py`
- **Утилиты**: `feature_flags.py`, `logging_bootstrap.py`, `sanitizer.py`

### `tests/` — Тесты
Все тесты проекта (60+ файлов):
- Unit тесты модулей
- Integration тесты
- Property-based тесты
- Тесты динамики состояния

**Импорты в тестах**: используйте `from src.core.* import ...`

### `scripts/` — Утилиты и инструменты

#### `scripts/debug/` — Отладочные скрипты
- `debug_*.py` — отладка компонентов
- `diagnose_*.py` — диагностика проблем
- `fix_*.py` — исправление данных

#### `scripts/tuning/` — Настройка параметров
- `parameter_sweep.py` — перебор параметров
- `aggregate_runs.py` — агрегация результатов

#### `scripts/visualize/` — Визуализация
- `scenario_heatmap.py` — тепловые карты
- `plot_*.py` — графики метрик

#### `scripts/dynamics_scenarios/` — Сценарии тестирования
- JSON сценарии для воспроизводимых тестов
- `run_scenario.py` — запуск сценариев

#### Корень `scripts/`
- **Управление памятью**: `analyze_memory.py`, `clear_memory.py`, `standardize_memory.py`
- **Управление флагами**: `manage_flags.py`
- **Утилиты**: `pytest_rerun_guard.py`, `snapshot_memory.py`

### `docs/` — Документация

#### Архитектура и дизайн
- **`perception_to_generation.md`** — архитектура цикла восприятие→генерация
- **`hexagonal_phase0_audit.md`** — аудит гексагональной архитектуры
- **`architecture_carve_out_plan.md`** — план выделения компонентов

#### Спецификации компонентов
- **`feature_flags.md`** — централизованные feature flags
- **`surprise_port.md`** — порт surprisal/prediction error
- **`metrics_schema.md`** — схема унифицированных метрик
- **`metrics_events.md`** — формат событий логирования
- **`novelty_heuristics.md`** — эвристики новизны (TF-IDF/semantic)
- **`novelty_path.md`** — пути вычисления новизны
- **`multilayer_decay.md`** — многослойная динамика состояния
- **`state_trust_valence_buffer.md`** — буферы trust/valence
- **`intent_classifier_design.md`** — дизайн классификатора намерений
- **`persistent_client.md`** — persistent runner (ping протокол, режимы)

#### Планы и задачи
- **`TODO.md`** — активные задачи (Iteration A)
- **`roadmap_phase1.md`** — дорожная карта Phase 1
- **`gap_analysis_20250916.md`** — анализ пробелов
- **`project_analysis_and_cleanup_plan.md`** — план очистки

#### Миграция и deprecation
- **`DEPRECATION_PROXIES_README.md`** — план вывода прокси-модулей
- **`metrics_deprecation.md`** — план вывода legacy CSV метрик
- **`memory_transformation_plan.md`** — план трансформации памяти

#### Установка и использование
- **`SETUP.md`** — установка окружения, LoRA тренировка
- **`QUICKSTART_MEMORY_IMPROVEMENTS.md`** — быстрый старт улучшений памяти

#### Отчеты и анализ
- **`code_review_report.md`** — отчет code review
- **`diagnostic_report.md`** — диагностический отчет
- **`PR_0001_visualizer_and_state_fix.md`** — PR описание

#### Дневники разработки
- **`docs/diary/`** — технические заметки по датам

### `data/` — Данные (в .gitignore)
- `data/memory_db/` — база ChromaDB
- `data/pretrained/` — предобученные модели
- `data/training_data/` — обучающие данные

### `logs/` — Логи (в .gitignore)
- Метрики (JSONL/CSV)
- События системы
- Отладочные логи

### `backups/` — Резервные копии (в .gitignore)
- Архивы логов
- Снапшоты памяти

### `archive/` — Устаревшие файлы
- Экспериментальные скрипты
- Старые тесты
- Временные файлы

## Правила работы

### Импорты
✅ **Правильно**:
```python
from src.core.brain import Brain
from src.core.memory import Memory
from src.core.feature_flags import surprise_port_enabled
```

❌ **Неправильно** (deprecated):
```python
from brain import Brain  # использует прокси
from memory import Memory  # deprecated
```

### Добавление новых файлов

1. **Модули ядра** → `src/core/`
2. **Тесты** → `tests/`
3. **Утилиты** → `scripts/` (или подпапки)
4. **Документация** → `docs/`
5. **Временные эксперименты** → `archive/`

### Тесты

Запуск всех тестов:
```bash
pytest tests/
```

Запуск конкретного теста:
```bash
pytest tests/test_memory.py
```

С покрытием:
```bash
pytest tests/ --cov=src/core
```

## Миграция

Проект постепенно мигрирует от монолитной структуры к гексагональной архитектуре (порты/адаптеры). Прокси-модули в корне будут удалены после завершения миграции всех зависимостей.

См. `docs/DEPRECATION_PROXIES_README.md` для деталей.
