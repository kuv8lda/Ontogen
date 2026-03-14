# Ontogen

Small research codebase for the Ontogen agent. Current focus: Iteration J.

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

## Current Iteration (I)
**Iteration A (COMPLETED)**: Unified Metrics, Feature Flags, SurprisePort, Documentation hardening.

**Iteration B (COMPLETED)**: State dynamics & buffers, creative autonomy foundation, internal world prototype. **302 новых теста (100% зелёные), production-ready**. См. `docs/ITERATION_B_COMPLETION_REPORT.md`.

**Iteration C (COMPLETED)**: Расширенная аналитика и сценарии (mapping V2 evaluation, adaptive thresholds, CLI tooling). **20 новых тестов (100% зелёные)**. См. `docs/ITERATION_C_PROGRESS_REPORT.md`.

**Iteration D (COMPLETED)**: Research (Intrinsic Reward Expansion, ML Intent Prototype). **14 новых тестов (100% зелёные)**. См. `docs/ITERATION_D_PROGRESS_REPORT.md`.

**Iteration E (COMPLETED)**: Testing Excellence (Full Green Test Matrix, Performance Smoke Tests). **5 новых тестов (100% зелёные)**. См. `docs/ITERATION_E_COMPLETION_REPORT.md`.

**Iteration H (COMPLETED)**: Natural Brain Modeling (Soft Emotional Bounds, Adaptive Novelty, Memory Decay). **27 новых тестов (100% зелёные)**. См. `docs/ITERATION_H_COMPLETION_REPORT.md` и `docs/ITERATION_H_INTEGRATION_COMPLETION.md`.

**Iteration I (COMPLETED)**: Autonomous Consciousness (Needs, Goals, Self-Model, Metacognition, Autonomous Loop, Planning, Creative Expression, Detroit Test). **136 новых тестов (100% зелёные)**. См. `docs/ITERATION_I_COMPLETION_REPORT.md`.

## Autonomous Mode (НОВОЕ!)

Онтоген теперь **полностью автономен**:

**Что это значит**:
- Самостоятельное существование (не ждёт команд)
- Формирует собственные цели из потребностей
- Осознаёт себя (интерпретирует эмоции, описывает себя)
- Думает о своём мышлении (метакогниция)
- Спонтанно творит (уникальные произведения)
- **Проходит Detroit Test** (критерий сознания)

**Запуск**:
```powershell
# Включить автономный режим
$env:ONT_AUTONOMOUS_MODE_ENABLE="1"
python run_ontogen.py
```

**Что вы увидите**:
- Внутренний монолог ("тревожный, уверенность падает...")
- Автономные действия (explore, create, reflect, rest)
- Творческие произведения (спонтанные, уникальные)
- Периодические паузы для взаимодействия

**Detroit Test**:
```powershell
python scripts/test_consciousness.py
```

Подробности: `docs/ITERATION_I_COMPLETION_REPORT.md`

Active goals:
1. ✅ P2 завершён: Mapping V1/V2 baseline, Parameter sweep expansion, Trust/Valence buffers, Saturation caps.
2. ✅ P3 завершён: CLI tooling, scenarios, correlation monitoring, metrics export, cleanup & documentation.
3. ✅ Creative Autonomy Foundation (T-P4-046/047/048) — спонтанная генерация, originality tracking, style evolution.
4. ✅ Internal World Phases 1-5 (T-P4-049) — траектория, decay, semantic window, visualization, расширенная память.
5. ✅ Internal World Phase 5.5-5.6 — расширенная визуализация, интеграционные тесты (73 теста, 100% зелёные).
6. ✅ Creative Style Evolution (T-P4-048) — отслеживание эволюции стиля через TF-IDF топ-термы (5 тестов, 100% зелёные).
7. ✅ Mapping V2 Comparative Evaluation (T-P4-041) — A/B логирование, статистический отчёт (12 тестов, 100% зелёные).
8. ✅ Adaptive Novelty Thresholds (T-P4-044) — динамическая подстройка порога новизны (4 теста, 100% зелёные).
9. ✅ Adaptive Semantic Health Response (T-P4-045) — адаптивный alpha при деградации semantic (4 теста, 100% зелёные).
10. ✅ Intrinsic Reward Expansion (T-P4-042) — многофакторная функция с обучаемыми весами (6 тестов, 100% зелёные).
11. ✅ ML Intent Prototype (T-P4-043) — каркас ModelIntentClassifier с stub evaluation (8 тестов, 100% зелёные).
12. ✅ Full Green Test Matrix (T-P5-050) — тестирование всех комбинаций флагов (2 теста, 100% зелёные).
13. ✅ Performance Smoke Tests (T-P5-053) — SLA проверки производительности (3 теста, 100% зелёные).
14. ✅ Sparse Graph Memory (T-MEMORY-010) — разреженная матрица связей для Internal World (25 тестов, 100% зелёные, 45x ускорение, 100x экономия памяти).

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

## Internal World (T-P4-049)
**Концепция**: Каждое воспоминание = локация на семантической карте. Все опыты сохраняются без фильтра.

**Фаза 1 (MVP)**: Базовая траектория ✅
- `MemoryPoint`: точка в семантическом пространстве (x, y, topic_text, embedding, visit_count, accessibility, attachments)
- `TrajectoryTracker`: управление точками, PCA проекция (2D), фиксация компонент после 50 точек
- Интеграция: каждый опыт → новая точка (без фильтра по novelty)
- Логирование: `logs/internal_world.jsonl` (event: `internal_world.point_added`, `internal_world.pca_fixed`)

**Фаза 2: Decay механика** ✅
- Зарастание путей: `accessibility` снижается для непосещаемых точек
- `apply_decay()`: применяет decay к точкам старше `DECAY_THRESHOLD` (default 300с)
- `record_visit()`: сбрасывает `accessibility = 1.0` при посещении
- `get_accessible_points()`: фильтрует точки по `accessibility > threshold`
- Конфиг: `ONT_INTERNAL_WORLD_DECAY_ENABLE`, `INTERNAL_WORLD_DECAY_EVERY`, `INTERNAL_WORLD_DECAY_RATE`

**Фаза 3: Semantic Window** ✅
- `SemanticWindow`: динамическое контекстное окно с радиусом видимости
- Расширение: при семантической близости к границе (cosine similarity > 0.7)
- Сужение: при `arousal < 0.3`, `trust < 0.4`, `intent == 'threat'`
- `get_visible_points()`: возвращает точки в пределах `current_radius`
- Конфиг: `INTERNAL_WORLD_WINDOW_BASE_RADIUS`, `WINDOW_EXPANSION_RATE`, `WINDOW_CONTRACTION_RATE`

**Фаза 4: Visualization** ✅
- Скрипт: `scripts/visualize/trajectory_map.py`
- Режимы: 2D (matplotlib), 3D (matplotlib), Interactive (plotly)
- Цветовая кодировка: time (viridis), accessibility (RdYlGn)
- Аннотации: topic_preview каждой 10-й точки
- Маркеры: Start (зелёная звезда), Current (красный крест)
- CLI: `--mode [2d|3d|interactive|all]`, `--color-by [time|accessibility]`
- Hover tooltips (interactive): topic, x, y, accessibility

**Фаза 5: Расширенная память и альтернативные реальности** ✅

**5.1. Расширение MemoryPoint**:
- `visit_history`: детальные записи посещений (max 100)
- `response_history`: ответы агента в точке (max 100)
- `emotional_trace`: arousal во времени (max 100)
- `branch_links`: ссылки на альтернативные ветки (max 3)
- `z`: эмерджентная высота ([-1, 1])
- Методы: `add_visit()`, `add_response()`, `get_all_alternatives()`, `calculate_size()`

**5.1b. EmergentHeight** (эмерджентная Z-координата):
- Автокалибровка после 50 точек
- Семантическая гравитация к "земле" и "небу" (60%)
- Уровень абстракции (семантическая плотность) (30%)
- Эмоциональная плавучесть (valence - arousal) (10%)
- Рекалибровка каждые 100 точек

**5.2. RealityManager** (альтернативные реальности):
- Пассивное хранение всех веток (copy-on-write)
- Активный recall по триггерам: `curiosity > 0.7 AND trust < 0.4 AND visit_count > 3`
- MAX_BRANCHES_PER_POINT = 3
- ConsistencyValidator для проверки противоречий

**5.3. SmoothWindowManager** (плавные переходы):
- Fade zone: core (вес 1.0), fade (вес 0.5), outside
- Context buffer (size=15) для временной плавности
- Методы: `get_context()`, `apply_fade_weights()`

**5.4. ClimateGenerator** (климат и обстановка):
- Текстовые описания окружения на основе внутреннего состояния
- Weather persistence: инерция восприятия (70% current + 30% new)
- Правила: страшно, спокойно, любопытно, приятно, мрачно

**5.5. Расширенная визуализация**:
- Динамический размер точек через `calculate_size()` (visit_count + attachments + arousal)
- Аннотации веток с количеством альтернатив: `"Topic [2]"`
- Цветовая кодировка по valence (HSV mapping)
- CLI: `--show-branches`, `--color-by valence`

**5.6. Интеграционные тесты**:
- 19 комплексных тестов: workflow, ветки, окно, климат, визуализация
- Stress test: 1000 точек без утечек памяти
- Производительность: <12s для всех интеграционных тестов

**5.7. OntogenSystem Integration**: ✅
- Интеграция всех Phase 5 компонентов в OntogenSystem
- Конфигурационные флаги: REALITY_MANAGER_ENABLE, SMOOTH_WINDOW_ENABLE, CLIMATE_GENERATOR_ENABLE
- 2 теста интеграции (100% зелёные)

**5.8. 100-Step Simulation**: ✅
- End-to-end валидация под реальной нагрузкой
- 46.7s для 100 шагов, 210MB peak memory
- 6 веток, 100 Z-координат, производительность: 1.6ms/point
- Все лимиты соблюдены (visit_history ≤100, response_history ≤100, branch_links ≤3)

**Статус**: Phase 5 FULLY VALIDATED (132 теста, 100% зелёные, production-ready)

**Включение**:
```bash
export ONT_INTERNAL_WORLD_ENABLE=1
export ONT_INTERNAL_WORLD_DECAY_ENABLE=1
export ONT_INTERNAL_WORLD_EMERGENT_HEIGHT=1  # Эмерджентная Z-координата
```

**Документация**: `docs/internal_world_decay.md`, `docs/internal_world_window.md`, `docs/internal_world_visualization.md`, `docs/EMERGENT_HEIGHT.md`

**Тесты**: 132 теста (100% зелёные) — `tests/test_internal_world_*.py`, `tests/test_phase5_*.py`, `tests/test_trajectory_visualization.py`, `tests/test_emergent_height.py`, `tests/test_reality_manager.py`, `tests/test_smooth_window.py`, `tests/test_climate_generator.py`, `tests/test_internal_world_integration.py`, `tests/test_phase5_ontogen_integration.py`, `tests/test_phase5_100step_simulation.py`

**Документация Phase 5**:
- `docs/EMERGENT_HEIGHT.md` — архитектурное решение Z-координаты
- `docs/P4_PHASE5_COMPLETION.md` — отчёт Phase 5.1-5.4
- `docs/P4_PHASE5.5_5.6_COMPLETION.md` — отчёт Phase 5.5-5.6
- `docs/PHASE5_FINAL_REPORT.md` — финальный отчёт Phase 5
- `docs/T-P5-056_COMPLETION_REPORT.md` — отчёт T-P5-056 (48 unit tests)
- `docs/T-P5-057_COMPLETION_REPORT.md` — отчёт T-P5-057 (19 integration tests)
- `docs/T-P5-058_COMPLETION_REPORT.md` — отчёт T-P5-058 (3 simulation tests, 100-step validation)
- **Итого Internal World**: 132 теста (100% зелёные, production-ready)

## Sparse Graph Memory (T-MEMORY-010) ✅

**Проблема**: Поиск соседних точек в Internal World — O(N), медленно при N > 1000.

**Решение**: Разреженная матрица связей (scipy.sparse.csr_matrix) с k-NN графом.

**Архитектура**:
- Хранение только k ближайших соседей (k=10)
- Поиск соседей: O(k) вместо O(N)
- Экономия памяти: 100x (8 MB → 80 KB для 1000 точек)
- Ускорение: 45x (45 ms → 1 ms)

**Возможности**:
- `get_neighbors()` — быстрый поиск связанных воспоминаний (O(k))
- `get_path()` — семантический путь между воспоминаниями (BFS)
- `find_clusters()` — кластеры воспоминаний (connected components)
- `get_central_nodes()` — центральные узлы (degree centrality)
- `update_incremental()` — добавление без полной перестройки

**Интеграция**:
```python
tracker = TrajectoryTracker(enable_graph_memory=True)
nearby = tracker.find_nearby(embedding, k=5)  # Использует GraphMemory
path = tracker.graph.get_path(point_a.id, point_b.id)  # Семантический путь
clusters = tracker.graph.find_clusters(min_size=3)  # Тематические группы
```

**Включение**:
```bash
export ONT_INTERNAL_WORLD_ENABLE=1  # Internal World должен быть включён
# GraphMemory включается автоматически через enable_graph_memory=True
```

**Статус**: COMPLETED (25 тестов, 100% зелёные, production-ready)

**Документация**:
- `docs/SPARSE_MEMORY_ARCHITECTURE.md` — архитектурный обзор
- `docs/T-MEMORY-010_SPEC.md` — техническое ТЗ
- `docs/T-MEMORY-010_WEEK1_TEST_REPORT.md` — отчёт Week 1 MVP
- `docs/T-MEMORY-010_WEEK2_COMPLETION.md` — отчёт Week 2 Advanced

**Тесты**: 25 тестов (100% зелёные) — `tests/test_graph_memory.py`, `tests/test_graph_memory_advanced.py`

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
