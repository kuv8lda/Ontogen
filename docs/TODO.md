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
Iteration A (ACTIVE) — Unified metrics, feature flags normalization, SurprisePort, базовая документация управления.
Iteration B (Next) — State dynamics & buffers (trust/valence saturation, intent formalization), parameter sweep расширение.
Iteration C — Расширенная аналитика и сценарии (визуализации, сценарные сравнения, расширенный analyzer).
Iteration D — Research (semantic refinement, mapping A/B evaluation, intrinsic reward expansion, ML intent prototype).
Iteration E — Testing Excellence (матрицы конфигураций, покрытие, флейки guard, performance smoke).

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

T-P2-020 Trust/Valence Buffer Metrics (PENDING)
 Rolling mean / std / saturation_ratio; event trust_valence.metrics каждые N шагов.

T-P2-021 Saturation & Soft Caps (PENDING)
 TRUST_SAT_CAP / VALENCE_SAT_CAP + tanh коррекция; тест overshoot stability.

T-P2-022 IntentClassifier Formalization (PENDING)
 `intent_classifier.py` rules + rationale tokens; покрытие тестами (rule coverage & fallback path).

T-P2-023 Mapping V1 vs V2 Baseline (PENDING)
 Линейный map_state_v1 + нынешний sigmoid map_state_v2; флаг ONT_GEN_MAPPING_V2; A/B snapshot diff допустимые границы.

T-P2-024 Parameter Sweep Expansion (PENDING)
 Добавить параметры: EMOTION_DECAY_FAST, MOOD_DECAY_SLOW, SEMANTIC_NOVELTY_ALPHA, ONT_GEN_MAPPING_V2, TRUST_SAT_CAP.

T-P2-025 Prediction Error Integration Refinement (PENDING)
 Централизовать вычисление prediction_error; лог metrics.prediction_error в unified поток.

T-P2-026 Intrinsic Reward Weight Config (PENDING)
 IR_WEIGHT_NOVELTY / IR_WEIGHT_SURPRISE / IR_WEIGHT_PRED_ERR + нормализация и тест пропорций.

## P3 Аналитика / Визуализации / Dev Speed

T-P3-037 CLI Tooling (PENDING)
 manage_flags.py (перенесено в P1 для introspection части), dump_state.py для мгновенного snapshot внутреннего состояния + последняя unified строка.

T-P3-038 Scenario Mixed Stress (PENDING)
 Добавить mixed_stress.json (комбинация высоких/низких новизны + быстрая смена sentiment), метрики насыщения.

T-P3-039 Rolling Correlation Delta Alerts (NEW)
 Автоматический расчёт rolling corr novelty↔curiosity / surprise↔valence и лог event при резком сдвиге (>Δ0.3 за окно).

T-P3-040 Metrics Dashboard Export Stub (NEW)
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
