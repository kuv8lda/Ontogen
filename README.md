# Ontogen

Small research codebase for the Ontogen agent. Current focus: Iteration A (Unified Metrics, Feature Flags, SurprisePort, Documentation hardening).

## Quick Start
Entry points:
- `run_ontogen.py` — запускает систему (`OntogenSystem`).
- `src/core/` — основная логика (core, memory, backend, ports).
- `scripts/` — вспомогательные сценарии (tuning, анализ динамики, сценарные прогоны).
- `docs/` — архитектура, дорожные карты, спецификации.

**Структура проекта**: См. [docs/PROJECT_STRUCTURE.md](docs/PROJECT_STRUCTURE.md) для подробного описания организации файлов и директорий.

Install & run (см. подробности в `docs/SETUP.md`):
```powershell
python -m pip install -e .
python run_ontogen.py
```

## Current Iteration (B)
**Iteration A (COMPLETED)**: Unified Metrics, Feature Flags, SurprisePort, Documentation hardening.

**Iteration B (ACTIVE)**: State dynamics & buffers, creative autonomy foundation, internal world prototype.

Active goals:
1. ✅ P2 завершён: Mapping V1/V2 baseline, Parameter sweep expansion, Trust/Valence buffers, Saturation caps.
2. ✅ P3 завершён: CLI tooling, scenarios, correlation monitoring, metrics export, cleanup & documentation.
3. 🔄 Creative Autonomy Foundation (T-P4-046/047/048) — спонтанная генерация, originality tracking.
4. 🔄 Internal World MVP (T-P4-049) — траектория в семантическом пространстве, динамические окна.

См. актуальный список задач в `docs/TODO.md` и отчёты `docs/P2_COMPLETION_REPORT.md`, `docs/P3_CLEANUP_REPORT.md`.

## Unified Metrics (Implemented)
Модуль `MetricsEmitter` (T-P1-010) реализован:
- Запись шага: {ts, step, novelty, sentiment, curiosity, surprise, trust, valence, arousal, mood, dopamine_spike, prediction_error, mapping_version, metrics_schema_version, gen_params, state_before/after}.
- Форматы: JSONL (`logs/metrics_state.jsonl`), опц. CSV (`ONT_METRICS_UNIFIED_CSV=1`). Включение эмиттера: `ONT_METRICS_UNIFIED_ENABLE=1`.
- Схема v1 документирована в `docs/metrics_schema.md`.
Legacy CSV метрики постепенно выводятся (см. `docs/metrics_deprecation.md`).

## Feature Flags Layer
Централизованный модуль `src/core/feature_flags.py` (T-P1-011) предоставляет кэшируемые аксессоры:
- `metrics_unified_enable()` / `metrics_unified_csv()`
- `gen_mapping_v2()`
- `surprise_port_enabled()`
- `enable_semantic_emb()`
Функция `invalidate()` используется в тестах при переустановке env. См. `docs/feature_flags.md`.

## Novelty & Memory (Current Behavior)
Текущая система новизны сочетает TF-IDF и семантический путь (если доступен), смешивание управляется `SEMANTIC_NOVELTY_ALPHA`, fallback-поведение fail-soft: ошибки приводят к возврату 0.0 для конкретного пути, пустая память ⇒ 1.0. Подробнее: `docs/novelty_path.md`.

## Multilayer Decay & Buffers
Многослойные компоненты (fast/slow) для trust/valence и decay для curiosity/arousal активируются через флаги (`ONT_MULTILAYER_DECAY_ENABLE`, буферные `ONT_TRUST_VALENCE_BUFFER` и связанные). Спецификация: `docs/multilayer_decay.md`, `docs/state_trust_valence_buffer.md`.

## Surprise / Prediction Error (SurprisePort v0 Implemented)
`SurprisePort` (T-P1-012) добавлен за флагом `ONT_SURPRISE_PORT_ENABLED=1`.
- Текущая модель: prediction_error = normalized surprise_raw/20 (см. `docs/surprise_port.md`).
- Источник сырых значений по-прежнему backend (`saiga_backend.py`), но нормализация и дальнейшая эволюция теперь централизованы.
- Будущие расширения: адаптивный divisor, отдельная модель ожиданий, добавление reason/source в unified schema (T-P1-013).

## Sentiment & Intent
SentimentPort (rule-based, опционально HF модель) уже реализован (`src/core/sentiment_port.py`), интеграция в unified metrics произойдёт при вводе эмиттера. Intent классификатор пока rule-based внутри core; формализация в отдельном `intent_classifier.py` запланирована в Iteration B.

## Generation Parameter Mapping (V1 vs V2)
Два режима маппирования внутреннего состояния на параметры генерации (T-P2-023):
- **V1 (linear)**: простое линейное масштабирование (baseline)
- **V2 (non-linear)**: многофакторная динамика с mood, trust, dopamine

Переключение: флаг `ONT_GEN_MAPPING_V2` (default: 0 = V1). Подробнее: `docs/genparams_non_linear.md`.

## Parameter Sweep & Analytics
- Parameter sweep: `scripts/tuning/parameter_sweep.py` (T-P2-024):
  - Базовые параметры: surprise_divisor, gains
  - Расширенные (флаг `--include-thresholds`): SEMANTIC_NOVELTY_ALPHA, decay params, saturation caps
  - Флаг `--mapping-v2` для тестирования V2 mapping
- Анализ динамики: `scripts/analyze_dynamics.py` (rolling correlations, enriched summary). Выходы в `logs/dyn_analysis/`.
- Визуализации сценариев: `scripts/visualize/scenario_heatmap.py`, scatter & correlation: `scripts/plot_novelty_curiosity.py`.

Подробнее: `docs/parameter_sweep_guide.md`.

## Scenarios
JSON сценарии в `scripts/dynamics_scenarios/` + универсальный `run_scenario.py`. Используются для воспроизводимых динамик и регрессий (novelty spikes, reward withdrawal и т.д.).

## Testing
Все текущие тесты зелёные (baseline достигнут). Маркеры `slow` и дополнительные матрицы будут добавлены позже (см. P5 в TODO). Генеративные property-тесты clamp инвариантов — в планах (T-P1-018).

## Logging & Deprecation
Переход от смешанной CSV/JSON модели к полностью структурированному событийному слою.
Стадии:
1. Dual-write (текущий, частично) — generation detail + legacy CSV.
2. Unified Metrics Emitter (state+generation) JSONL.
3. Отложенное отключение legacy CSV и чистка визуализаций.
4. Введение schema version bump policy.

Документы:
- `docs/metrics_events.md` — текущая схема событий генерации.
- `docs/metrics_deprecation.md` — план вывода legacy CSV.
- `docs/metrics_schema.md` (будет) — унифицированная строка состояния.

## Persistent Helper (Windows)
Скрипт `scripts/start_helper.ps1` автоматизирует:
- Архивацию старых логов в `backups/`.
- Остановку зависших persistent процессов.
- Запуск persistent runner и health probe.
Подробная документация: `docs/persistent_client.md` (режимы, ping протокол, ENV управление, failure modes, безопасный rollback).

Подробная документация: docs/persistent_client.md (режимы, ping протокол, ENV управление, failure modes, безопасный rollback).

## Data & Reproducibility
Каталог `data/` исключён из git (см. `.gitignore`). Для обмена небольших обучающих corpora используйте артефакты (или добавляйте выборочно через `git add -f`).

## Debug & Diagnostics Tools
Инструменты для отладки и диагностики системы:
- **Debug скрипты**: `scripts/debug/` — отладка памяти, промптов, новизны. См. [scripts/debug/README.md](scripts/debug/README.md).
- **Diagnostics CLI**: `scripts/diagnostics/memory_diagnostics.py` — унифицированный инструмент для memory diagnostics. См. [scripts/diagnostics/README.md](scripts/diagnostics/README.md).
- **State snapshot**: `scripts/dump_state.py` — мгновенный snapshot внутреннего состояния (json/table).
- **Metrics export**: `scripts/export_metrics_snapshot.py` — агрегация percentiles для dashboards.

## Roadmap
Подробности фаз и расширений — `docs/roadmap_phase1.md` и актуальный `docs/TODO.md`.

## Code Quality & Maintenance
- **Dead code audit**: `docs/DEAD_CODE_AUDIT.md` — аудит неиспользуемого кода (статус: 0 критичных, 0 потенциальных).
- **Cleanup report**: `docs/P3_CLEANUP_REPORT.md` — отчёт о выполненном cleanup (архивирование, документация).
- **Project structure**: `docs/PROJECT_STRUCTURE.md` — подробное описание организации файлов.

## Contributing Notes
- Избегайте прямого вызова `os.getenv` в новых модулях → используйте `src/core/feature_flags.py`.
- Все новые метрики документировать и (по возможности) добавить в unified schema.
- Лог формата: event ключевое_слово.домен.действие, payload плоский (primitive / short lists).
- Debug скрипты: см. документацию в `scripts/debug/README.md` и `scripts/diagnostics/README.md`.

## License / Status
Исследовательский проект; лицензирование TBD (по умолчанию все права защищены до явного указания). Для внешних вкладов уточните условия заранее.

---
Документ обновлён под Iteration B (state dynamics & creative autonomy). Iteration A завершена. Для исторических деталей смотрите историю git.
