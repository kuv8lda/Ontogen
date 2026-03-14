# Ontogen TODO (2025-10-11)

Фокус (приоритеты): 1) Стабильность/безопасность данных 2) Наблюдаемость 3) Управляемость (фич-флаги / rollback) 4) Архитектурная ясность 5) Аналитика/визуализации 6) Dev speed 7) Исследования.

Статусы: PENDING / IN_PROGRESS / BLOCKED / DONE / DEFERRED

## Legend приоритетов
- P1 — критично (риски некорректного состояния / трудно диагностировать)
- P2 — важно (точность / снижение риска деградации)
- P3 — полезно (ускоряет разработку / расширяет анализ)
- P4 — исследование / эксперимент

## Итеративные вехи
Iteration A (Baseline Observability & Flags) — unify metrics, feature flags, SurprisePort, docs.
Iteration B (State Dynamics & Buffers) — trust/valence metrics, saturation, intent formalization, parameter sweep.
Iteration C (Analytics & Scenarios) — сценарии, расширенная визуализация, enriched analyzer.
Iteration D (Research) — semantic flag refinement, mapping A/B, intrinsic reward expansion, ML intent prototype (deferred).
Iteration E (Testing Excellence) — 100% green pytest across matrices, coverage & flakiness guard.

## Свод выполненных из прежнего списка (не повторяем):
TF-IDF novelty fallback, потокобезопасный rebuild, фоновые rebuild & watchdog, blending novelty, config validation, dual decay (fast vs mood), базовый non-linear mapping (без флага), mock backend, intent влияние (частично), intrinsic reward skeleton, semantic embeddings базовая интеграция, skip reasons & novelty heuristics, persistent client disable flag.

## P1 Стабильность / Наблюдаемость / Контроль

T-P1-010 Unified metrics row
  Goal: единая запись/шаг: step, novelty, sentiment, curiosity, surprise, trust, valence, arousal, mood, dopamine_spike, mapping_version, gen_params (subset), prediction_error.
  Steps:
   - Добавить MetricsEmitter (порт) или расширение logging_bootstrap.
   - Атомическая сборка state snapshot перед апдейтом и после (before/after).
   - CSV + JSONL (schema v1) в logs/metrics_state.*
   - Тест: парсинг файла, валидные диапазоны [0,1] для нормированных ключей.

T-P1-011 Feature flags normalization
  Flags: ONT_ENABLE_SEMANTIC_EMB, ONT_GEN_MAPPING_V2, ONT_SURPRISE_PORT_ENABLED, ONT_METRICS_UNIFIED_ENABLE.
  Steps: модуль feature_flags.py + чтение env с кешем; fallback значения.
  Tests: toggling each flag -> поведение не ломает базовые тесты (smoke set).

T-P1-012 SurprisePort abstraction
  Interface: get_last() / compute(tokens, logprobs) -> (value, source, reason).
  Refactor: core._acquire_surprise делегирует.
  Tests: fallback из backend.last_surprise, simulate error -> graceful 0.

T-P1-013 Config validation integration
  Ensure validate_config() вызывается в run_ontogen.py / bootstrap один раз.
  Emit metrics.config_adjustments при изменениях.

T-P1-014 Persistent client documentation
  README section: цель, протокол ping, ENV отключения, CI usage, failure modes.

T-P1-015 Novelty heuristics rationale expansion
  Добавить раздел Overlap Heuristic & Threshold Selection.

T-P1-016 Green Pytest Initiative (Baseline)
  Goal: все существующие тесты НЕ deselected (если не slow) и зелёные.
  Steps:
   - Собрать список deselected / skipped (pytest -vv --maxfail=1 -k '')
   - Категоризировать: missing deps (sklearn, sentence-transformers), conditional env.
   - Добавить extras group test-deps в pyproject для полной матрицы.
   - Ввести markers: slow, optional_semantic.
   - Порог: 0 xfail кроме явно документированных исследовательских.
  Deliverable: docs/diagnostic_report.md обновление секции Testing.

T-P1-017 Test flakiness guard
  Wrapper скрипт rerun-on-fail (до 2 попыток) → отчёт flaky_tests.json (counts, seeds).

T-P1-018 State clamp invariant tests expansion
  Добавить property-like тесты случайных апдейтов: ни один ключ не выходит за [0,1].

T-P1-019 Memory resource guard
  Монитор: при росте TF-IDF матрицы > MEMORY_TFIDF_MAX_FEATURES*ROWS threshold -> лог event memory.tfidf.trim.suggest.

## P2 Динамика состояния и буферы

T-P2-020 Trust/Valence buffer metrics
  Rolling mean / std / saturation_ratio, event trust_valence.metrics каждые N шагов.

T-P2-021 Saturation & soft caps
  Параметры TRUST_SAT_CAP, VALENCE_SAT_CAP, нелинейная tanh-коррекция, тест overshoot.

T-P2-022 IntentClassifier formalization
  Модуль intent_classifier.py: rules + future hook model; возвращает (intent, confidence, rationale tokens).
  Замена разбросанной логики; тесты rule coverage.

T-P2-023 Mapping V1 baseline + flag
  Ввести map_state_v1 (линейный), map_state_v2 (существующий sigmoid). Флаг ONT_GEN_MAPPING_V2.
  A/B тест: snapshot diff допустим в пределах documentированной формулы.

T-P2-024 Parameter sweep expansion
  Включить EMOTION_DECAY_FAST, MOOD_DECAY_SLOW, SEMANTIC_NOVELTY_ALPHA, ONT_GEN_MAPPING_V2, TRUST_SAT_CAP.

T-P2-025 Prediction error integration refinement
  Централизовать вычисление prediction_error и его вклад curiosity/valence; логирование metrics.prediction_error.

T-P2-026 Intrinsic reward weight config
  Коэффициенты: IR_WEIGHT_NOVELTY, IR_WEIGHT_SURPRISE, IR_WEIGHT_PRED_ERR; тест нормализации.

## P3 Аналитика / Визуализации / Dev Speed

T-P3-030 Scenario harness (DONE baseline)
  Реализовано: scripts/dynamics_scenarios/*.json + run_scenario.py (generic). Существующий scenario_runner.py остаётся для наборов. Pending: mixed_stress.json.

T-P3-031 Scatter & rolling correlations (DONE)
  Реализовано: scripts/plot_novelty_curiosity.py (scatter) + analyze_dynamics.py (rolling corr). Доп. расширение не требуется сейчас.

T-P3-032 Curiosity heatmap (DONE)
  Реализовано: scripts/visualize/scenario_heatmap.py (heatmap + delta subplot) покрывает цель.

T-P3-033 Enriched dynamics analyzer (DONE)
  Реализовано: analyze_dynamics.py генерирует logs/dyn_analysis/summary.json (stats + percentiles + top5 +/- sentiment).

T-P3-034 SentimentPort (DONE baseline)
  Реализовано: src/core/sentiment_port.py (RuleBased + HF adapters). Интеграция в core при внедрении unified metrics.

T-P3-035 Architecture path doc (DONE)
  Добавлено: docs/perception_to_generation.md с mermaid диаграммой.

T-P3-036 Metrics schema versioning (PENDING)
  Следующий шаг после unified metrics emitter (см. P1) – добавить metrics_schema_version.

T-P3-037 CLI tooling (PENDING)
  manage_flags.py и dump_state.py ещё не созданы.
## Дополнительно выполнено (2025-10-11 batch2)
Scenario harness JSON (novelty_spike, reward_withdrawal, praise_threat), generic run_scenario.py, enriched dynamics summary (stats + percentiles + top5 sentiment), scatter & rolling correlation coverage (plot_novelty_curiosity + analyze_dynamics), curiosity heatmap (scenario_heatmap), SentimentPort baseline, расширенный parameter_sweep (--include-thresholds, --mapping-v2), архитектурный документ perception_to_generation.md.

## P4 Исследования / Продвинутые функции

T-P4-040 Semantic embedding flag refinement
  Явный выключатель, fallback chain: semantic → TF-IDF → provider; тест цепочки при частичных сбоях.

T-P4-041 Mapping V2 comparative evaluation
  A/B логирование mapping_version, delta temperature/top_p, статистический отчёт.

T-P4-042 Intrinsic reward expansion
  Функция многофакторная: комбинировать нормализованные novelty, surprise, prediction_error с learnable weights (env seed). (DEFERRED обучения weight).

T-P4-043 ML Intent prototype (DEFERRED)
  Заглушка класса ModelIntentClassifier + минимальный pipeline evaluation stub.

T-P4-044 Adaptive novelty thresholds
  Динамическая адаптация MEMORY_STORE_MIN_NOVELTY по rolling average density; исследовательский флаг.

## P5 Testing Excellence & Tooling

T-P5-050 Full green test matrix
  Матрицы: (semantic on/off) × (tfidf on/off) × (mapping v1/v2). Прогон в CI, отчет matrix_results.json.

T-P5-051 Coverage report
  Pytest --cov src --cov-report xml + badge (локально docs/coverage_badge.svg).

T-P5-052 Flaky detector integration
  Интеграция с T-P1-017: провалившиеся >1 раза помечаются flaky=true в отчёте.

T-P5-053 Performance smoke tests
  3 быстрых сценария (short inputs) с тайм-бюджетами; превышение -> metrics.perf_regression.

## Общие риски и меры
- Рост сложности флагов → централизованный feature_flags + тест toggling.
- Дублирование метрик → unified emitter + schema_version.
- Потенциальные регрессии mapping → A/B логирование + rollback флаг.
- Рост времени CI → маркировка slow/optional, отдельная nightly матрица.
- Семантические модели недоступны → явный флаг + fallback pipeline.

## Интеграционные шаги (рекомендация порядка)
1. Флаги + unified metrics (T-P1-010..012, 011).  
2. Green Pytest baseline (T-P1-016) до внедрения новых фич.  
3. Trust/Valence buffers & intent formalization (T-P2-020..022).  
4. Mapping V1/V2 флаг + sweep (T-P2-023..024).  
5. Аналитика и визуализации (T-P3-*).  
6. Research расширения (P4) по мере стабилизации baseline.  
7. Testing excellence (P5) закрепляет качество.

## Метрики успеха
- Crash-free runs > 99% за последние 100 сценариев.
- Средняя задержка novelty вычислений < 5ms (TF-IDF) / <150ms (semantic) при включении.
- 0 незакрытых P1 багов > 72h.
- Coverage ≥ 80% (core, memory, dynamics).
- Flaky rate < 2%.

---
Автоматически сгенерировано помощником 2025-10-11. Разрешено редактировать вручную.
