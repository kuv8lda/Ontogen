# Copilot Instructions for Ontogen

Concise guidance for AI coding agents to be productive immediately.

## 1. Архитектурная картина (Hexagonal миграция Phase 1)
- Переход к Ports & Adapters: контракты в `src/core/ports.py` (BrainBackend, MemoryPort, WorldPort, PromptBuilderPort, ResponseCleanerPort, LoggingPort, EmbeddingProvider).
- Пока ещё присутствует монолит оркестрации в `src/core/core.py` (цикл восприятие → обновление internal_state → генерация → логирование). Его части постепенно будут вынесены за счёт PromptBuilderPort / ResponseCleanerPort / LoggingPort.
- Backend для генерации текста разделяется: классический GPT2 (в `brain.py`) и Saiga/llama через адаптер `src/core/saiga_backend.py` (крупный файл ~1400 строк, подлежит упрощению). Объединяющий интерфейс: BrainBackend.
- Память (`src/core/memory.py`) смешивает доменную логику (новизна, эвристики rebuild) и инфраструктуру (ChromaDB, бэкапы) — планируется выделение MemoryAdapter позже.
- Наблюдаемость унифицируется через LoggingPort: реализация в `src/core/logging_adapters.py` + bootstrap `src/core/logging_bootstrap.py`. Постепенная замена `print` и прямых CSV.

## 2. Ключевые рабочие потоки
- Запуск агента: `python run_ontogen.py` (добавляет `src/core` в `sys.path`, конфигурирует стандартный logging, запускает `core.main()` или `OntogenSystem`).
- Persistent helper (Saiga) на Windows: `scripts/start_helper.ps1` (архивирование логов, остановка старых процессов, dry-run модель, health/ping). Логи в `backups/` и `logs/`.
- Параметрический sweep динамики: `python scripts/tuning/parameter_sweep.py [--no-stub]` → результаты JSON/CSV в `logs/tuning/runs/`, агрегирование `scripts/tuning/aggregate_runs.py`.
- Визуализация динамики: `python -m scripts.visualize_dynamics --csv logs/dynamics_full.csv` и `python -m scripts.analyze_dynamics`.
- Новизна/диагностика памяти: см. скрипты в `scripts/diagnostics/` и отчёты в `docs/`.

## 3. Конвенции и паттерны
- Env-переменные управляют поведением (см. `config.py`): префикс `ONT_` / `ONTOGEN_` (e.g. `ONT_FORCE_SAIGA`, `ONT_MEMORY_TFIDF_EAGER_BUILD`, `ONT_LOG_BEHAVIOR_CHANGES`). При добавлении новых флагов — следовать префиксу и boolean парсингу (значения '1','true','True').
- Новизна: multi-layer (TF-IDF + semantic embeddings) c blend `semantic_alpha` (см. README). Не нарушать порядок fallback: semantic → (если недоступно или ниже порога) TF-IDF.
- Surprisal (prediction error) вычисляется в backend (Saiga) и прокидывается через публичные поля BrainBackend (`last_surprise`, `last_surprise_source`, `last_surprise_reason`). Не превращать это в побочный глобальный синглтон.
- Логирование мигрирует на LoggingPort: при изменении кода сначала пытаться использовать `get_logger()` из `logging_bootstrap`. Сводные JSONL события: типы `metric` / `dynamics` + уровни (`info`, `debug`).
- Исключения: временно широкие `except Exception: pass` — НЕ ужесточать массово; добавлять локальные лог-записи через LoggingPort с уровнем `warning`/`error`.
- Печать пользователя / UX (основной цикл) пока допускает `print` для интерактивного режима; внутренняя диагностика переводится на LoggingPort.

## 4. Файлы-ориентиры
- `src/core/ports.py` — единственный источник правды по интерфейсам портов.
- `src/core/saiga_backend.py` — пример сложного адаптера с поэтапной заменой print → логгер.
- `src/core/logging_adapters.py` / `logging_bootstrap.py` — текущее ядро наблюдаемости.
- `src/core/memory.py` — реализация новизны (эвристики rebuild, TF-IDF + semantic). Изучить прежде чем трогать novelty path.
- `docs/hexagonal_phase0_audit.md` — карта будущей декомпозиции.

## 5. Добавление нового кода
- Предпочитай расширение через новые адаптеры/порты вместо модификации монолитов; если нужно добавить поведение в `core.py`, подумай о Port.
- Если нужно логирование воспоминаний/динамики: используй `logger.log_dynamics_row({...})` (добавь минимум timestamp на стороне адаптера, не в caller).
- Новые env-флаги: добавь в `config.py`, документируй кратко комментариями и (при необходимости) README.
- Тесты: быстрые юнит-тесты не должны загружать большие модели — использовать MockBrainAdapter (см. тесты / фикстуры) или stub режим в параметрическом sweep.

## 6. Ограничения и антипаттерны
- Не перемещать/удалять legacy shim-файлы до завершения миграции фаз (см. audit doc).
- Не смешивать прямой CSV вывод в новых местах — вместо этого через LoggingPort; позже появится адаптер для файлов/экспорта.
- Не добавлять глобальные синглтоны состояния кроме предусмотренного bootstrap логгера.
- Не вызывать дорогостоящие rebuild (semantic) синхронно внутри горячих путей — использовать существующие флаги и фоновые потоки.

## 7. Быстрый пример использования LoggingPort
```python
from src.core.logging_bootstrap import get_logger
log = get_logger()
log.info("cycle.start", step=step_id)
log.log_metric_row({"step": step_id, "surprise": backend.last_surprise})
```
