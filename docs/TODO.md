# Ontogen TODO (Active Iteration A — 2025-10-11)

Фокус текущей активной итерации (Iteration A):
1) Стабильность и безопасность данных
2) Наблюдаемость и единая метрика состояния
3) Управляемость через централизованные feature flags и контролируемые переключения
4) Архитектурная ясность (миграция от легаси точек к портам)

Глобальный порядок приоритетов (не менялся): 1) Стабильность/безопасность данных 2) Наблюдаемость 3) Управляемость (фич-флаги / rollback) 4) Архитектурная ясность 5) Аналитика/визуализации 6) Dev speed 7) Исследования.

Статусы: PENDING / IN_PROGRESS / BLOCKED / DONE / DEFERRED (в списке ниже оставляем только актуальные незавершённые задачи, выполненные удалены для снижения шума)

## Legend приоритетов
- P1 — критично (риски некорректного состояния / трудно диагностировать)
- P2 — важно (точность / снижение риска деградации)
- P3 — полезно (ускоряет разработку / расширяет анализ)
- P4 — исследование / эксперимент

## Итеративные вехи (дорожная карта)
Iteration A (COMPLETED) — Unified metrics, feature flags normalization, SurprisePort, базовая документация управления.
Iteration B (ACTIVE) — State dynamics & buffers, creative autonomy foundation, internal world prototype.
Iteration C — Расширенная аналитика и сценарии (визуализации, сценарные сравнения, расширенный analyzer).
Iteration D — Research (semantic refinement, mapping A/B evaluation, intrinsic reward expansion, ML intent prototype).
Iteration E — Testing Excellence (матрицы конфигураций, покрытие, флейки guard, performance smoke).
Iteration F — Internal World Expansion (full terrain system, multi-agent support, civilization mechanics).

## Недавно выполнено (свод, не дублируем в активных задачах)
Green pytest baseline (все актуальные тесты зелёные), TF-IDF fallback chain, потокобезопасный и фоновые rebuild + watchdog, novelty blending, config validation bootstrap, dual decay, базовый non-linear mapping (без варианта V1/V2), mock backend, начальная интеграция semantic embeddings, novelty heuristics + skip reasons, persistent client enable/disable logic, SentimentPort baseline, scenario harness & базовая аналитика (scatter, heatmap, enriched dynamics), perception_to_generation архитектурный документ.

Эти элементы исключены из активного списка чтобы снизить когнитивную нагрузку.

## P1 Стабильность / Наблюдаемость / Контроль (Iteration A focus)

T-P1-010 Unified Metrics Emitter (DONE)
 Реализован MetricsEmitter с атомарной записью шага в JSONL (+ опциональный CSV). Поля: step, ts, novelty, sentiment, curiosity, surprise, trust, valence, arousal, mood, dopamine_spike, prediction_error, mapping_version, gen_params (subset), state_before/after (trust, valence, curiosity, mood), metrics_schema_version=1. Интегрирован в OntogenSystem._update_internal_state(). Включается: ONT_METRICS_UNIFIED_ENABLE=1, CSV: ONT_METRICS_UNIFIED_CSV=1. Тесты: test_metrics_emitter.py (4), test_metrics_emitter_validation.py (9). Док: docs/metrics_schema.md.

T-P1-011 Feature Flags Normalization (COMPLETED)
 Реализован модуль `src/core/feature_flags.py` + тесты + документация `docs/feature_flags.md`. Флаги: ONT_GEN_MAPPING_V2, ONT_SURPRISE_PORT_ENABLED, ONT_METRICS_UNIFIED_ENABLE, ONT_METRICS_UNIFIED_CSV, ONT_ENABLE_SEMANTIC_EMB.

T-P1-012 SurprisePort Abstraction (COMPLETED v0)
 Добавлен `src/core/surprise_port.py` + интеграция в core (за флагом ONT_SURPRISE_PORT_ENABLED). Текущая версия использует backend `last_surprise`; нормализация + prediction_error alias. Док: `docs/surprise_port.md`. Future: токены/логпробы + schema расширение.

T-P1-013 Metrics Schema Versioning (DONE)
 Внедрён SCHEMA_VERSION=1 в MetricsEmitter + bump policy (semver-like) в docs/metrics_schema.md. Тесты: test_schema_version_always_present, test_schema_version_constant_matches_doc, test_multiple_emits_same_version.

T-P1-014 Feature Flags Introspection CLI (DONE)
 Реализована утилита `scripts/manage_flags.py` с командами: list (json/table), get <flag>, snapshot [--output]. Тесты: test_manage_flags.py (list_json, list_table, get_flag, get_unknown_flag, snapshot).

T-P1-015 Persistent Client Documentation (DONE)
 Создан docs/persistent_client.md с полным описанием: режимы (dry/normal/autorestart), ping протокол (JSON команды), ENV управление (PERSISTENT_HELPER_PORT и др.), failure modes, безопасный rollback. Ссылка добавлена в README.

T-P1-016 Novelty Heuristics Rationale Expansion (DONE)
 Создан docs/novelty_heuristics.md с полным описанием: dual-path architecture, TF-IDF/semantic rationale, blending formula (α=0.6), overlap heuristic, repeat suppression (EPS=0.015, CLAMP=0.03), threshold selection, burst/ordering heuristics, performance characteristics.

T-P1-017 Flakiness Guard (DONE)
 Реализован scripts/pytest_rerun_guard.py: автоматический повтор упавших тестов (1 раз), агрегация в logs/flaky_tests.json с полями count, seeds. Тесты: test_pytest_rerun_guard.py (test_rerun_guard_creates_flaky_json, test_rerun_guard_aggregates_counts).

T-P1-018 State Clamp Invariant Property Tests (DONE)
 Реализованы property-based тесты в test_state_clamp_property.py: test_random_deltas_stay_in_bounds (50 итераций случайных дельт), test_extreme_deltas_clamped, test_nan_values_handled, test_sequential_updates_stable (100 последовательных обновлений). Проверяют что состояние остаётся в естественных границах [-0.5, 1.5] после clamp.

T-P1-019 Memory Resource Guard Extension (DONE)
 Реализован модуль memory_resource_guard.py с функциями check_tfidf_matrix_size() и emit_tfidf_trim_suggestion(). Интегрирован в Memory._build_tfidf_index(). При превышении порога (ONT_MEMORY_TFIDF_TRIM_THRESHOLD, default 1M) логируется event memory.tfidf.trim.suggest с рекомендациями MEMORY_TFIDF_MAX_DOCS/MAX_FEATURES. Тесты: test_memory_resource_guard.py (6 unit), test_memory_resource_guard_integration.py (2 integration).

T-P1-020 Logging Noise Budget (DONE)
 Реализован LoggingNoiseGuard с rolling window (60с), per-category счётчиками, warning при превышении лимита (100 events/window). Интегрирован в logging_bootstrap (флаг ONT_LOGGING_NOISE_GUARD). Тесты: test_logging_noise_guard.py (8 тестов).

T-P1-021 Structured Error Envelope (DONE)
 Реализован ErrorEnvelope с полями: event, error_type, transient, details_hash (SHA256 первых 100 символов). ErrorAggregator для подсчёта идентичных ошибок. Тесты: test_error_envelope.py (9 тестов).

T-P1-022 Semantic Path Health Metric (DONE)
 Реализован модуль semantic_health.py с функцией emit_semantic_health(). Метрики: enabled (bool), fail_streak (int), avg_novelty_last_k (float|None), ts. Интервал по умолчанию 300с. Тесты: test_semantic_health.py (5 тестов).

T-P1-023 Thread Guard Integration Hardening (DONE)
 Реализован модуль thread_guard.py с функциями check_thread_count() и apply_thread_guard_action(). Интегрирован в OntogenSystem.run() за THREAD_GUARD_POLL_EVERY. Soft limit (THREAD_SOFT_LIMIT) → логирует thread.guard.soft + рекомендацию. Hard limit (THREAD_DISABLE_BACKGROUND_AT) → отключает MEMORY_TFIDF_BACKGROUND_REBUILD + логирует thread.guard.hard (idempotent). Тесты: test_thread_guard.py (9 тестов).

T-P1-024 Config Drift Detector (DONE)
 Реализован модуль config_drift.py: capture_baseline() хеширует важные ключи (ONT_GEN_MAPPING_V2, SEMANTIC_NOVELTY_ALPHA и др.), check_drift() обнаруживает runtime изменения и логирует config.drift.detected. Тесты: test_config_drift.py (8 тестов).

## P2 Динамика состояния и буферы (Next After A)

T-P2-020 Trust/Valence Buffer Metrics (DONE)
 Реализован метод _emit_buffer_metrics() для эмиссии mean/std/saturation_ratio.
 Эмитируется каждые TRUST_VALENCE_BUFFER_LOG_EVERY шагов в event trust_valence.metrics.
 Saturation ratio: доля значений с |v| > 0.8 (экстремальные состояния).
 Тесты: test_buffer_metrics.py (7 тестов).

T-P2-021 Saturation & Soft Caps (DONE)
 Реализован метод _apply_soft_cap() с tanh коррекцией для мягкого ограничения overshoot.
 Параметры: TRUST_SAT_CAP (default 0.95), VALENCE_SAT_CAP (default 0.95).
 Интегрировано в _apply_dynamics() для multilayer режима.
 Тесты: test_saturation_soft_caps.py (10 тестов).

T-P2-022 IntentClassifier Formalization (DONE)
 Создан модуль src/core/intent_classifier.py с классом IntentClassifier.
 Метод classify() возвращает dict с intent + rationale (список сработавших ключевых слов).
 Интегрирован в OntogenSystem через self._intent_classifier.
 Тесты: test_intent_classifier.py (14 тестов).

T-P2-023 Mapping V1 vs V2 Baseline (DONE)
 Реализованы map_state_v1 (линейный) и map_state_v2 (нелинейный) в genparam_utils.py.
 Dispatch через adjust_generation_params с флагом ONT_GEN_MAPPING_V2.
 Тесты: test_mapping_v1_v2.py (11 тестов) включая статистический отчет на 100 состояниях.
 Документированы допустимые границы delta в docs/genparams_non_linear.md.
 Допустимые границы: temperature delta < 2.0, avg ~0.3; top_p delta < 0.3.

T-P2-024 Parameter Sweep Expansion (DONE)
 Расширен scripts/tuning/parameter_sweep.py новыми параметрами:
 - SEMANTIC_NOVELTY_ALPHA [0.3, 0.5, 0.7]
 - EMOTION_DECAY_FAST [0.05, 0.08, 0.1]
 - MOOD_DECAY_SLOW [0.005, 0.008, 0.01]
 - TRUST_SAT_CAP [0.90, 0.95, 0.98]
 - VALENCE_SAT_CAP [0.90, 0.95, 0.98]
 Флаг --include-thresholds активирует расширенный grid.
 Флаг --mapping-v2 включает ONT_GEN_MAPPING_V2=1.
 Тесты: test_parameter_sweep_expansion.py (3 теста).

T-P2-025 Prediction Error Integration Refinement (DONE)
 Централизован метод _compute_prediction_error() для единообразного вычисления.
 Используется в _apply_dynamics() и _emit_dynamics_log().
 Добавлено логирование отдельного события metrics.prediction_error.
 Тесты: test_prediction_error_centralized.py (8 тестов).

T-P2-026 Intrinsic Reward Weight Config (DONE)
 Добавлены ENV параметры: IR_WEIGHT_NOVELTY (0.4), IR_WEIGHT_SURPRISE (0.3), IR_WEIGHT_PRED_ERR (0.3).
 Автоматическая нормализация: сумма весов = 1.0 в __init__.
 IntrinsicRewardModule теперь вычисляет 3 компонента: novelty, surprise, pred_err.
 Тесты: test_intrinsic_reward_weights.py (11 тестов).

## P3 Аналитика / Визуализации / Dev Speed

T-P3-037 CLI Tooling (DONE)
 Реализован scripts/dump_state.py для мгновенного snapshot внутреннего состояния.
 Читает последнюю строку из logs/metrics_state.jsonl, извлекает state_after + метаданные.
 Форматы: --format json|table, опциональный --output FILE.
 Тесты: test_dump_state.py (7 тестов).
 Использование: python scripts/dump_state.py [--format json|table] [--output FILE]

T-P3-038 Scenario Mixed Stress (DONE)
 Реализован scripts/dynamics_scenarios/mixed_stress.json с комбинацией стрессовых условий.
 Паттерн: чередование высокой/низкой новизны + быстрая смена sentiment (позитив ↔ негатив).
 Метрики насыщения: curiosity_saturation, valence_saturation, novelty_range, valence_swings.
 Violations: mixed_stress_low_saturation (<0.2), mixed_stress_low_reactivity (<3 swings).
 Тесты: tests/test_scenario_mixed_stress.py (6 тестов).
 Документация: scripts/dynamics_scenarios/README.md.
 Использование: python -m scripts.dynamics_scenarios.run_scenario --file scripts/dynamics_scenarios/mixed_stress.json

T-P3-039 Rolling Correlation Delta Alerts (DONE)
 Реализован модуль src/core/correlation_monitor.py с классом CorrelationMonitor.
 Мониторинг rolling корреляций: novelty↔curiosity, surprise↔valence.
 Alert при резком сдвиге (delta > threshold, default 0.3) → логируется в alerts массив.
 Параметры: window_size (default 50), alert_threshold (default 0.3).
 Методы: update(novelty, curiosity, surprise, valence), get_stats().
 Интеграция: correlation_integration.py → maybe_init_correlation_monitor() в __init__, maybe_update_correlations() в _update_internal_state().
 Включение: ONT_CORRELATION_MONITOR_ENABLE=1, ONT_CORRELATION_WINDOW_SIZE, ONT_CORRELATION_ALERT_THRESHOLD.
 Тесты: test_correlation_monitor.py (9 unit), test_correlation_integration.py (3 integration).

T-P3-040 Metrics Dashboard Export Stub (DONE)
 Реализован scripts/export_metrics_snapshot.py с агрегацией percentiles (p50, p95, p99).
 Формат: {"window": N, "records_found": M, "metrics": {"novelty": {"p50": X, "p95": Y, "p99": Z}, ...}}.
 Тесты: tests/test_export_metrics_snapshot.py (8 тестов).
 Использование: python scripts/export_metrics_snapshot.py [--window N] [--output FILE]

T-P3-041 Trajectory Visualization Script (NEW, HIGH PRIORITY)
 **Часть Internal World MVP (T-P4-049)**
 Скрипт: scripts/visualize/trajectory_map.py.
 Вход: logs/internal_world.jsonl (события internal_world.point_added).
 Выход: trajectory_map.png (matplotlib scatter plot с цветовой кодировкой по времени/абстрактности).
 Функции: plot_trajectory_2d(), plot_trajectory_3d(), annotate_topics().
 Интерактивность (опционально): plotly для zoom/hover с текстом темы.
 Тесты: test_trajectory_plot_generation, test_color_mapping, test_annotation_placement.
 Статус: ACTIVE (Фаза 2B, после T-P4-049).

## P4 Исследования / Продвинутые функции

T-P4-040 Semantic Embedding Flag Refinement (PENDING)
 Централизованный выключатель + fallback chain semantic → TF-IDF → provider; тестирование частичных отказов.
 Тесты: test_semantic_fallback_chain, test_semantic_partial_failure.

T-P4-041 Mapping V2 Comparative Evaluation (PENDING)
 A/B логирование mapping_version, delta temperature/top_p, статистический отчёт.
 Тесты: test_mapping_v1_v2_comparison, test_mapping_statistical_report.

T-P4-042 Intrinsic Reward Expansion (DEFERRED)
 Многофакторная функция нормально-формированных весов; обучение весов отложено.

T-P4-043 ML Intent Prototype (DEFERRED)
 Каркас ModelIntentClassifier + stub evaluation.

T-P4-044 Adaptive Novelty Thresholds (PENDING)
 Динамика MEMORY_STORE_MIN_NOVELTY через rolling density.
 Тесты: test_adaptive_threshold_adjustment, test_threshold_stability.

T-P4-045 Adaptive Semantic Health Response (PENDING)
 Использовать semantic_health (T-P1-022) для временного понижения SEMANTIC_NOVELTY_ALPHA при деградации.
 Тесты: test_semantic_health_alpha_adjustment, test_alpha_recovery.

T-P4-046 Creative Autonomy Foundation (NEW, HIGH PRIORITY)
 Добавить в internal_state: creative_drive (0..1), creative_impulse_cooldown (int).
 Триггер спонтанного творчества: curiosity > 0.7 AND creative_drive > 0.6 AND cooldown == 0.
 Метод: _maybe_trigger_creative_impulse() в _update_internal_state().
 Логирование: event creative.impulse.triggered с полями {drive, curiosity, cooldown_reset}.
 Тесты: test_creative_impulse_trigger, test_creative_cooldown, test_creative_state_bounds.

T-P4-047 Creative Output Storage (NEW, HIGH PRIORITY)
 Отдельная коллекция ChromaDB: type="creation", metadata: {created_at, originality_score, style_signature}.
 Методы: Memory.store_creation(), Memory.retrieve_creations().
 Функция compute_originality(text, memory) → TF-IDF + semantic distance от всех creation.
 Логирование: event creative.output.stored, creative.originality.computed.
 Тесты: test_creation_storage, test_creation_retrieval_isolation, test_originality_metric.

T-P4-048 Creative Style Evolution (NEW, MEDIUM PRIORITY)
 Вычислять style_signature: hash первых 3 TF-IDF топ-термов из creation.
 Метод: Memory.get_style_evolution() → [(timestamp, style_signature)].
 Логирование: event creative.style.evolution каждые 10 созданий.
 Тесты: test_style_signature_consistency, test_style_evolution_tracking.

T-P4-049 Internal World MVP — Trajectory & Semantic Windows (NEW, HIGH PRIORITY)
 **Минимальный прототип для проверки концепции (параллельно с творчеством)**
 Модуль: src/core/internal_world.py.
 
 **Класс TrajectoryTracker**: список точек [(x, y, z, topic_text, timestamp)].
 Проекция: PCA 2D от semantic embeddings (детерминированная, быстрая).
 Абстрактность (z): простая эвристика (avg_word_length / corpus_frequency).
 Методы: add_point(topic_text, embedding), get_trajectory(), get_current_position().
 
 **Класс SemanticWindow**: динамическое окно видимости.
 Поля: base_radius (float), current_radius (float), expansion_rate (float), contraction_rate (float).
 Методы:
 - get_visible_area(position) → список точек в пределах current_radius.
 - expand(trigger_reason) → увеличивает current_radius (max = base_radius * 3).
 - contract(trigger_reason) → уменьшает current_radius (min = base_radius * 0.5).
 - get_accessible_topics(position) → темы в пределах окна.
 
 **Триггеры расширения**:
 - curiosity > 0.7 → expand(reason='high_curiosity', rate=0.1).
 - creative_drive > 0.6 → expand(reason='creative_impulse', rate=0.15).
 - Длительное пребывание (>10 шагов) → expand(reason='exploration', rate=0.05).
 
 **Триггеры сужения**:
 - arousal < 0.3 → contract(reason='low_arousal', rate=0.08).
 - trust < 0.4 → contract(reason='low_trust', rate=0.12).
 - threat intent detected → contract(reason='threat_response', rate=0.2).
 
 **Аэроплан механика**: временное игнорирование границ окна за счёт cognitive_energy (новый параметр).
 cognitive_energy: восстанавливается +0.05/шаг, тратится -0.3 на аэроплан, min=0, max=1.
 
 Визуализация: scripts/visualize/trajectory_map.py (scatter plot + окружность текущего окна).
 Логирование: 
 - event internal_world.point_added {x, y, z, topic_preview}.
 - event internal_world.window.expanded {old_radius, new_radius, reason}.
 - event internal_world.window.contracted {old_radius, new_radius, reason}.
 - event internal_world.aeroplane.used {from, to, distance, energy_cost}.
 
 **Без**: интерполяции рельефа, полной логистики, биомов, consistency проверок.
 **Цель**: проверить динамику окон + семантические кластеры.
 
 Тесты: test_trajectory_point_addition, test_pca_projection_deterministic, test_abstractness_heuristic,
        test_window_expansion_triggers, test_window_contraction_triggers, test_window_bounds,
        test_cognitive_energy_mechanics, test_aeroplane_distance_limit.
 Статус: ACTIVE (Фаза 2B, параллельно T-P4-046/047).

T-P4-049b Internal World — Terrain Interpolation (NEW, RESEARCH)
 **Расширение MVP после успешной валидации**
 Интерполяция высоты между точками: linear → cubic spline → kriging (по мере усложнения).
 Spatial indexing: R-tree или KD-tree для быстрого поиска ближайших точек (при >1000 точек).
 Методы: interpolate_height(x, y), get_local_terrain(position, radius).
 Оптимизация: кэширование интерполированных значений, ленивое вычисление.
 Логирование: event internal_world.terrain.interpolated с полями {method, cache_hit}.
 Тесты: test_interpolation_smoothness, test_spatial_index_performance, test_cache_efficiency.
 Статус: DEFERRED до успешной валидации T-P4-049 MVP.

T-P4-050 Internal World — Terrain Consistency (NEW, RESEARCH)
 Правила формирования рельефа: если путешественник делает кольцо, проверять consistency.
 Метод: validate_terrain_consistency() → обнаруживает противоречия (высокие координаты → равнины без обоснования).
 Действия при несоответствии: (1) обосновать рельеф через промежуточные точки, (2) сменить направление.
 Логирование: event internal_world.terrain.inconsistency_detected, internal_world.terrain.resolved.
 Тесты: test_terrain_loop_consistency, test_terrain_resolution_strategies.
 Статус: DEFERRED до T-P4-049.

T-P4-051 Internal World — Logistics System (NEW, RESEARCH)
 Типы логистики:
 - Тропы: малая дистанция, сравнимая высота, только по земле.
 - Мосты: через воду/пропасти, сравнимая высота, дедуктивные умозаключения.
 - Тарзанки: большая разница высот, абстракция↔конкретика, примеры↔обобщение.
 - Скалолазание: постепенное восхождение, пошаговые рассуждения, требует опорных точек.
 - Аэроплан: творческий скачок, далёкие концепции, требует когнитивной энергии.
 - Тоннели: через горы/глубину, прямое препятствие.
 Класс LogisticsManager: create_path(from, to, terrain) → выбирает тип + строит маршрут.
 Логирование: event internal_world.logistics.path_created с полями {type, distance, cost}.
 Тесты: test_logistics_type_selection, test_path_cost_calculation, test_path_constraints.
 Статус: DEFERRED до T-P4-050.

T-P4-052 Internal World — Biomes & Locations (NEW, RESEARCH)
 Типы биомов: озёра, реки, моря, пляжи, горы, пустыни, джунгли, равнины, поля, леса, цветущие сады.
 Привязка биомов к семантике: океан = глубокие философские темы, горы = сложные абстракции, равнины = простые темы.
 Метод: assign_biome(position, terrain) → определяет биом по высоте + окружению.
 Строительство: Traveler.build_structure(type, position) → дом, мост, и т.д.
 Логирование: event internal_world.biome.assigned, internal_world.structure.built.
 Тесты: test_biome_assignment, test_structure_building, test_biome_semantic_mapping.
 Статус: DEFERRED до T-P4-051.

T-P4-053 Internal World — Topic Transition Smoothing (NEW, RESEARCH)
 Механизм плавной смены темы: если целевая тема слишком далеко, прокладывать путь через промежуточные семантические окна.
 Пример: океан далеко → путь через "равнины умиротворения" → "реки бытия" → океан.
 Метод: plan_smooth_transition(current_topic, target_topic, max_distance) → список промежуточных тем.
 Логирование: event internal_world.transition.planned, internal_world.transition.step.
 Тесты: test_smooth_transition_planning, test_transition_distance_limit, test_intermediate_topics.
 Статус: DEFERRED до T-P4-052.

T-P4-054 Internal World — Multi-Agent Support (NEW, LONG-TERM)
 Поддержка нескольких путешественников в одном мире.
 Взаимодействие: агенты могут встречаться, строить совместные структуры, формировать цивилизацию.
 Синхронизация: shared SemanticTerrain, conflict resolution при одновременном строительстве.
 Логирование: event internal_world.agent.interaction, internal_world.civilization.formed.
 Тесты: test_multi_agent_movement, test_shared_terrain, test_structure_conflict_resolution.
 Статус: DEFERRED, долгосрочная перспектива (Iteration F).

## P5 Testing Excellence & Tooling

T-P5-050 Full Green Test Matrix (PENDING)
 Матрицы: semantic on/off × tfidf on/off × mapping v1/v2; артефакт matrix_results.json.
 Тесты: test_matrix_all_combinations, test_matrix_results_format.

T-P5-051 Coverage Report (PENDING)
 Pytest --cov src; badge генерация (docs/coverage_badge.svg).
 Минимальный порог: 85% для core модулей.

T-P5-052 Flaky Detector Integration (PENDING)
 Интеграция результата T-P1-017 в junit/xml или JSON артефакт с flaky=true пометкой.

T-P5-053 Performance Smoke Tests (PENDING)
 3 быстрых сценария с SLA; лог metrics.perf_regression при нарушении.
 Сценарии: (1) 100 шагов < 60s, (2) memory retrieval < 50ms, (3) novelty computation < 10ms.

T-P5-054 Resource Usage Snapshot Test (PENDING)
 Тесты, проверяющие что запуск сценария не создаёт >X потоков и открытых дескрипторов (baseline guard).
 Пороги: threads < 20, file descriptors < 100.

T-P5-055 Creative Module Unit Tests (NEW, HIGH PRIORITY)
 Покрытие: creative_impulse_trigger, originality_metric, style_evolution.
 Минимум 90% coverage для новых модулей (T-P4-046, T-P4-047, T-P4-048).
 Тесты: test_creative_impulse_conditions, test_originality_calculation, test_style_signature_generation.

T-P5-056 Internal World MVP Tests (NEW, HIGH PRIORITY)
 **Минимальные тесты для MVP (T-P4-049)**
 Покрытие: trajectory tracking, PCA projection, abstractness heuristic.
 Unit тесты: test_add_point, test_pca_deterministic, test_abstractness_calculation.
 Integration тесты: test_trajectory_50_points, test_visualization_generation.
 Property-based: test_pca_projection_bounds (все точки в [-10, 10] после нормализации).
 Минимум 85% coverage для internal_world.py.
 Статус: ACTIVE (Фаза 2B).

T-P5-056b Internal World Full Tests (NEW, RESEARCH)
 **Расширенные тесты для полной системы**
 Покрытие: terrain interpolation, logistics pathfinding, biome assignment.
 Property-based тесты: terrain consistency, path validity, interpolation smoothness.
 Тесты: test_terrain_interpolation_smooth, test_logistics_path_valid, test_biome_semantic_consistency.
 Статус: DEFERRED до реализации T-P4-049b+.

## Общие риски и меры (актуализировано)
- Распылённые os.getenv вызовы → централизованный feature_flags (T-P1-011) ✓.
- Несогласованные форматы метрик → Unified Metrics + schema versioning (T-P1-010/013) ✓.
- Потенциальные скрытые деградации новизны → semantic_health + adaptive thresholds (T-P1-022 / P4-045).
- Лог-шум и IO нагрузка → logging noise budget (T-P1-020) ✓.
- Рост числа потоков при фоновых rebuild → thread guard hardening (T-P1-023) ✓.
- Необнаруженный drift параметров в рантайме → config drift detector (T-P1-024) ✓.
- Ошибки без нормализованных признаков → structured error envelope (T-P1-021) ✓.
- Спам творческих импульсов → creative_impulse_cooldown механизм (T-P4-046).
- Низкая оригинальность созданий → строгий порог originality_score, логирование (T-P4-047).
- Загрязнение основной памяти творчеством → изоляция в отдельную коллекцию (T-P4-047).
- Производительность Internal World → ленивое вычисление рельефа, spatial indexing (T-P4-049b+).
- **MVP риски Internal World**:
  - PCA проекция нестабильна при малом числе точек (<10) → требуется минимум 20 точек для осмысленной визуализации.
  - Абстрактность эвристика может давать шум → логировать распределение z-значений для валидации.
  - Память: 100 точек × 768-dim embedding ≈ 300KB (приемлемо), но при 10K+ нужна оптимизация.

## Интеграционный порядок (Iteration B)

**Фаза 1: Завершение динамики состояния (приоритет)**
1. T-P2-020 Trust/Valence Buffer Metrics (завершить эмиссию)
2. T-P2-021 Saturation & Soft Caps
3. T-P2-025 Prediction Error Refinement (централизация)
4. T-P2-026 Intrinsic Reward Weight Config

**Фаза 2A: Творческая автономность (высокий приоритет)**
5. T-P4-046 Creative Autonomy Foundation
6. T-P4-047 Creative Output Storage
7. T-P5-055 Creative Module Unit Tests
8. T-P4-048 Creative Style Evolution

**Фаза 2B: Internal World MVP (параллельно с 2A, высокий приоритет)**
9a. T-P4-049 Internal World MVP — Trajectory & Visualization
9b. T-P5-056 Internal World MVP Tests
9c. T-P3-041 Trajectory Visualization Script

**Фаза 3: Аналитика и инструменты (средний приоритет)**
10. T-P3-037 CLI Tooling (dump_state.py)
11. T-P3-038 Scenario Mixed Stress

**Фаза 4: Формализация и расширения (низкий приоритет)**
12. T-P3-039 Rolling Correlation Delta Alerts

**Фаза 2B: Internal World MVP (параллельно с творчеством, высокий приоритет)**
9b. T-P4-049 Internal World MVP — Trajectory & Visualization
9c. T-P3-041 Trajectory Visualization Script (см. ниже)

**Фаза 5: Internal World Expansion (исследование, после MVP)**
15. T-P4-049b Internal World — Terrain Interpolation
16. T-P4-050 Internal World — Terrain Consistency
17. T-P4-051 Internal World — Logistics System
18. T-P4-052 Internal World — Biomes & Locations
19. T-P4-053 Internal World — Topic Transition Smoothing
20. T-P5-056 Internal World Module Tests

**Примечание**: Internal World (T-P4-049+) — долгосрочная исследовательская задача, требует стабильного фундамента творчества. Начинать только после завершения Фазы 2 и стабилизации.

## Метрики успеха (Iteration B фокус)
- Crash-free runs > 99% за последние 100 сценариев (сохраняется из Iteration A).
- Unified metrics coverage ≥ 95% шагов (сохраняется).
- Trust/Valence buffer metrics эмитятся корректно каждые N шагов.
- Спонтанная генерация творческого контента ≥ 1 раз за 50 шагов (при высоком curiosity).
- Originality score новых созданий > 0.7 в 80% случаев.
- **Internal World MVP**: траектория из ≥50 точек формирует визуально различимые семантические кластеры.
- **Trajectory visualization**: успешная генерация trajectory_map.png за <5s для 100 точек.
- 0 незакрытых P1/P2 багов > 72h.
- Logging noise: ни одна категория не превышает лимит > 2 раз подряд (сохраняется).

## Открытые вопросы для Internal World MVP (требуют решения до реализации T-P4-049)
1. **Semantic projection stability**: Как фиксировать PCA проекцию при добавлении новых точек?
   - Вариант A: Пересчитывать PCA каждый раз (простой, но координаты "плывут").
   - Вариант B: Фиксировать PCA после первых N точек (стабильно, но новые точки могут выходить за bounds).
   - **Решение**: Вариант B с N=50, новые точки проецируются на зафиксированные компоненты.

2. **Abstractness measurement**: Какую эвристику использовать?
   - Вариант A: avg_word_length (простой, но грубый).
   - Вариант B: inverse corpus frequency (точнее, но требует корпуса).
   - Вариант C: специальная модель (сложно, отложено).
   - **Решение**: Вариант B с fallback на A, корпус = все сохранённые воспоминания.

3. **Visualization performance**: Как обрабатывать >1000 точек?
   - Вариант A: Отрисовывать все (медленно при >5000).
   - Вариант B: Sampling последних N точек (быстро, но теряется история).
   - Вариант C: Level-of-detail (сложно).
   - **Решение**: Вариант B с N=500 для интерактивной визуализации, полная история в статичном PNG.

## Примечание об обновлении
Iteration A завершена (все P1 задачи DONE). Iteration B активна: фокус на завершении динамики состояния + фундамент творческой автономности + Internal World MVP (параллельно). Полная Internal World система — долгосрочная перспектива (Iteration F), начинать только после успешной валидации MVP.

---
Обновлено 2025-01-XX. Разрешено редактировать вручную.3-040 Metrics Dashboard Export Stub (NEW)
 Скрипт export_metrics_snapshot.py → агрегирует percentiles за последние N шагов в JSON для внешней визуализации.
*Раздел batch2 объединён в «Недавно выполнено» выше для компактности.*

## P4 Исследования / Продвинутые функции

T-P4-040 Semantic Embedding Flag Refinement (PENDING)
 Централизованный выключатель + fallback chain semantic → TF-IDF → provider; тестирование частичных отказов.

T-P4-041 Mapping V2 Comparative Evaluation (PENDING)
 A/B логирование mapping_version, delta temperature/top_p, статистический отчёт.

T-P4-042 Intrinsic Reward Expansion (DEFERRED)
 Многофакторная функция нормально-формированных весов; обучение весов отложено.

T-P4-043 ML Intent Prototype (DEFERRED)
 Каркас ModelIntentClassifier + stub evaluation.

T-P4-044 Adaptive Novelty Thresholds (PENDING)
 Динамика MEMORY_STORE_MIN_NOVELTY через rolling density.

T-P4-045 Adaptive Semantic Health Response (NEW)
 Использовать semantic_health (T-P1-022) для временного понижения SEMANTIC_NOVELTY_ALPHA при деградации.

## P5 Testing Excellence & Tooling

T-P5-050 Full Green Test Matrix (PENDING)
 Матрицы: semantic on/off × tfidf on/off × mapping v1/v2; артефакт matrix_results.json.

T-P5-051 Coverage Report (PENDING)
 Pytest --cov src; badge генерация (docs/coverage_badge.svg).

T-P5-052 Flaky Detector Integration (PENDING)
 Интеграция результата T-P1-017 в junit/xml или JSON артефакт с flaky=true пометкой.

T-P5-053 Performance Smoke Tests (PENDING)
 3 быстрых сценария с SLA; лог metrics.perf_regression при нарушении.

T-P5-054 Resource Usage Snapshot Test (NEW)
 Тесты, проверяющие что запуск сценария не создаёт >X потоков и открытых дескрипторов (baseline guard).

## Общие риски и меры (актуализировано)
- Распылённые os.getenv вызовы → централизованный feature_flags (T-P1-011).
- Несогласованные форматы метрик → Unified Metrics + schema versioning (T-P1-010/013).
- Потенциальные скрытые деградации новизны → semantic_health + adaptive thresholds (T-P1-022 / P4-045).
- Лог-шум и IO нагрузка → logging noise budget (T-P1-020).
- Рост числа потоков при фоновых rebuild → thread guard hardening (T-P1-023).
- Необнаруженный drift параметров в рантайме → config drift detector (T-P1-024).
- Ошибки без нормализованных признаков → structured error envelope (T-P1-021).

## Интеграционный порядок (активен порядок Iteration A)
1. Unified Metrics Emitter + Schema (T-P1-010, T-P1-013)
2. Feature Flags Normalization (T-P1-011) + CLI Introspection (частично T-P1-014)
3. SurprisePort (T-P1-012)
4. Logging Noise Budget & Structured Error Envelope (T-P1-020, T-P1-021)
5. Semantic Health Metric (T-P1-022) → подготовка к адаптивным механизмам
6. Thread Guard Hardening & Resource Guards (T-P1-023, T-P1-019)
7. Config Drift Detector (T-P1-024)
8. Инвариантные property-тесты (T-P1-018)
9. Flakiness Guard (T-P1-017) + интеграция в будущее P5

Завершение этих пунктов = окончание Iteration A. После ревью → переход к Iteration B.

## Метрики успеха (Iteration A фокус)
- Crash-free runs > 99% за последние 100 сценариев.
- Unified metrics coverage ≥ 95% шагов (без пропусков записей).
- Средняя задержка novelty вычислений < 5ms (TF-IDF) / <150ms (semantic) при включении.
- 0 незакрытых P1 багов > 72h.
- Logging noise: ни одна категория не превышает установленный лимит > 2 раз подряд.

## Примечание об обновлении
Этот файл очищен от выполненных задач ради концентрации. Исторические данные отражены в git history.

---
Автоматически сгенерировано помощником 2025-10-11. Разрешено редактировать вручную.
