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

T-P1-010 Unified Metrics Emitter (IN_PROGRESS)
 Goal: единая атомарная запись шага: step, novelty, sentiment, curiosity, surprise, trust, valence, arousal, mood, dopamine_spike, mapping_version, gen_params (subset), prediction_error, metrics_schema_version.
 Deliverables:
  - Порт MetricsEmitter (или адаптер поверх logging_bootstrap) с buffer + flush.
  - before/after snapshot (state_pre/state_post) — минимально: trust, valence, curiosity, mood.
  - JSONL (metrics_state.jsonl) + CSV (опционально за флагом) v1 schema.
  - Тест парсинга и валидации диапазонов [0,1]; fail fast при несоответствии.
  - Док: docs/metrics_schema.md (v1, поля, типы, инварианты).

T-P1-011 Feature Flags Normalization (PENDING)
 Flags: ONT_GEN_MAPPING_V2, ONT_SURPRISE_PORT_ENABLED, ONT_METRICS_UNIFIED_ENABLE, (резерв ONT_ENABLE_SEMANTIC_EMB -> алиас к существующим семантическим параметрам).
 Steps:
  - Модуль `src/core/feature_flags.py` с кешируемым чтением + invalidate().
  - Единая точка получения флагов в core вместо разбросанных os.getenv.
  - Тесты toggling: smoke сценарий при каждом флаге on/off.

T-P1-012 SurprisePort Abstraction (PENDING)
 Interface: SurprisePort.compute(tokens, logprobs)-> (value, source, reason) + get_last().
 Refactor: заменить core внутреннюю функцию на инъекцию порта.
 Флаг: ONT_SURPRISE_PORT_ENABLED (graceful fallback = 0 при ошибке).

T-P1-013 Metrics Schema Versioning (PENDING)
 Внедрить metrics_schema_version в Unified Metrics (T-P1-010 dependency) + bump policy (semver-like: MAJOR несовместимо, MINOR добавлены поля, PATCH незначительные корректировки).

T-P1-014 Feature Flags Introspection CLI (PENDING)
 Утилита `scripts/manage_flags.py list|set|snapshot` для оперативной диагностики; вывод JSON/таблица.

T-P1-015 Persistent Client Documentation (PENDING)
 README раздел: режимы, ping протокол, ENV enable/disable, failure modes, безопасный rollback.

T-P1-016 Novelty Heuristics Rationale Expansion (PENDING)
 Добавить docs/novelty_heuristics.md (раздел Overlap Heuristic & Threshold Selection + формулы blending + repeat suppression rationale).

T-P1-017 Flakiness Guard (PENDING)
 Скрипт `scripts/pytest_rerun_guard.py`: при падении теста 1 повтор; агрегировать flaky_tests.json с counts, seeds.
 Интеграция артефакта в docs/diagnostic_report.md.

T-P1-018 State Clamp Invariant Property Tests (PENDING)
 Генеративные тесты случайных дельт: проверка что после update/clamp ни один из публичных ключей не выходит за [0,1].

T-P1-019 Memory Resource Guard Extension (PENDING)
 Добавить эвристику мониторинга роста TF-IDF матрицы: при product(features*docs) > threshold логировать event memory.tfidf.trim.suggest и рекомендацию параметров.

T-P1-020 Logging Noise Budget (NEW)
 Цель: предотвратить деградацию из-за избыточных events. Ввести счётчик per-category и warning при превышении rate.

T-P1-021 Structured Error Envelope (NEW)
 Унифицировать формат ошибок портов: {event, error_type, transient, details_hash}. Тест: идентичные ошибки агрегируются.

T-P1-022 Semantic Path Health Metric (NEW)
 Периодически логировать metrics.semantic_health (enabled, fail_streak, avg_novelty_last_k). Подготовка к адаптивным порогам.

T-P1-023 Thread Guard Integration Hardening (NEW)
 Сейчас THREAD_GUARD_POLL_EVERY управляет только проверкой. Добавить действие: при soft превышении — event + рекомендация; при hard — disable optional background rebuild features (idempotent).

T-P1-024 Config Drift Detector (NEW)
 Хешировать важные конфигурационные ключи при старте; при runtime изменении env (если разрешено) — логировать config.drift.detected.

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
