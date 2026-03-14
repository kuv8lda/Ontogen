# Ontogen TODO

**Дата обновления**: 2025-12-02  
**Текущая итерация**: Iteration J (Memory System Overhaul) + Iteration K (Play Mode & Consciousness)

---

## Статусы задач
- **PENDING** — запланировано, не начато
- **IN_PROGRESS** — в работе
- **BLOCKED** — заблокировано
- **DONE** — завершено
- **DEFERRED** — отложено

## Статус итераций
- **P1** — критично (риски некорректного состояния) — **COMPLETED**
- **P2** — важно (точность, снижение риска) — **COMPLETED**
- **P3** — полезно (ускорение разработки) — **COMPLETED**
- **P4** — исследования / продвинутые функции
- **P5** — тестирование и инструменты

- **Iteration A** (Unified Metrics, Feature Flags) — ✅ COMPLETED (... тестов, см. `docs/ITERATION_A_COMPLETION_REPORT.md`)
- **Iteration B** (Creative Autonomy, Internal World) — ✅ COMPLETED (302 теста, см. `docs/ITERATION_B_COMPLETION_REPORT.md`)
- **Iteration C** (Аналитика и сценарии) — ✅ COMPLETED (20 тестов, см. `docs/ITERATION_C_PROGRESS_REPORT.md`)
- **Iteration D** (Research: IR, ML Intent) — ✅ COMPLETED (14 тестов, см. `docs/ITERATION_D_PROGRESS_REPORT.md`)
- **Iteration E** (Testing Excellence) — ✅ COMPLETED (5 тестов, см. `docs/ITERATION_E_COMPLETION_REPORT.md`)
- **Iteration F** (Internal World Expansion) — ✅ COMPLETED (34 теста, см. `docs/ITERATION_F_COMPLETION_REPORT.md`)
- **Iteration G** (Advanced Semantics) — ✅ COMPLETED (27 тестов, см. `docs/ITERATION_G_COMPLETION_REPORT.md`)
- **Iteration H** (Natural Brain Modeling) — ✅ COMPLETED (... тестов, см. `docs/ITERATION_H_COMPLETION_REPORT.md`)
- **Iteration I** (Autonomous Consciousness) — ✅ COMPLETED (136 тестов, см. `docs/ITERATION_I_COMPLETION_REPORT.md`)
- **Iteration J** (Memory System Overhaul) — 🔴 URGENT (см. `docs/ITERATION_J_PLAN.md`)
- **Iteration K** (Phenomenal Consciousness) — 🔄 PLANNED
- **Iteration L** (Multi-Agent) — ⏸️ DEFERRED

---

## Iteration C ✅ COMPLETED*

### T-P4-041 Mapping V2 Comparative Evaluation ✅ COMPLETED
A/B логирование mapping_version, статистический отчёт delta temperature/top_p
**Тесты**: test_mapping_v1_v2_comparison, test_mapping_statistical_report (12 тестов, 100% зелёные)  
**Скрипт**: scripts/generate_mapping_report.py  
**Отчёт**: docs/T-P4-041_COMPLETION_REPORT.md  
**Приоритет**: HIGH  
**Статус**: DONE (2025-01-26)

### T-P4-044 Adaptive Novelty Thresholds ✅ COMPLETED
Динамика MEMORY_STORE_MIN_NOVELTY через rolling density
**Тесты**: test_adaptive_threshold_adjustment, test_threshold_stability (4 теста, 100% зелёные)  
**Модуль**: src/core/adaptive_thresholds.py  
**Отчёт**: docs/T-P4-044_COMPLETION_REPORT.md  
**Приоритет**: MEDIUM  
**Статус**: DONE (2025-01-26)

### T-P4-045 Adaptive Semantic Health Response ✅ COMPLETED
Временное понижение SEMANTIC_NOVELTY_ALPHA при деградации semantic_health
**Тесты**: test_semantic_health_alpha_adjustment, test_alpha_recovery (4 теста, 100% зелёные)  
**Модуль**: src/core/semantic_health.py  
**Отчёт**: docs/T-P4-045_COMPLETION_REPORT.md  
**Приоритет**: MEDIUM  
**Статус**: DONE (2025-01-26)

---

## Iteration D ✅ COMPLETED*

### T-P4-042 Intrinsic Reward Expansion ✅ COMPLETED
Многофакторная функция нормально-формированных обучаемых весов
**Тесты**: test_basic_computation, test_weight_normalization, test_adaptive_weights (6 тестов, 100% зелёные)  
**Модуль**: src/core/intrinsic_reward_v2.py  
**Отчёт**: docs/T-P4-042_COMPLETION_REPORT.md  
**Приоритет**: HIGH  
**Статус**: DONE (2025-01-26)

### T-P4-043 ML Intent Prototype ✅ COMPLETED
Каркас ModelIntentClassifier (требует обучающих данных) + stub evaluation
**Тесты**: test_initialization, test_feature_extraction, test_training (8 тестов, 100% зелёные)  
**Модуль**: src/core/ml_intent_classifier.py  
**Отчёт**: docs/T-P4-043_COMPLETION_REPORT.md  
**Приоритет**: MEDIUM  
**Статус**: DONE (2025-01-26)

---

## Iteration E ✅ COMPLETED*

### T-P5-050 Full Green Test Matrix ✅ COMPLETED
Матрицы semantic on/off × tfidf on/off × mapping v1/v2
**Артефакт**: matrix_results.json  
**Тесты**: test_matrix_all_combinations, test_matrix_results_format (2 теста, 100% зелёные)  
**Модуль**: tests/test_green_matrix.py  
**Приоритет**: MEDIUM  
**Статус**: DONE (2025-01-26)

### T-P5-053 Performance Smoke Tests ✅ COMPLETED
100 шагов <120s, memory retrieval <500ms, novelty <50ms
**Тесты**: test_memory_retrieval_performance, test_novelty_computation_performance, test_100_steps_performance (3 теста, 100% зелёные)  
**Модуль**: tests/test_performance_smoke.py  
**Приоритет**: MEDIUM  
**Статус**: DONE (2025-01-26)

### T-P5-052 Flaky Detector Integration ⏸️ DEFERRED
Интеграция T-P1-017 в junit/xml с flaky=true пометкой  
**Приоритет**: LOW  
**Статус**: DEFERRED (низкий приоритет, нет критичных flaky тестов)

---

## Iteration F ✅ COMPLETED*

### Internal World Expansion
- ✅ T-P4-049b Terrain Interpolation — COMPLETED (6 тестов, 100% зелёные, см. docs/T-P4-049b_COMPLETION_REPORT.md)
- ✅ T-P4-050 Terrain Consistency — COMPLETED (8 тестов, 100% зелёные, см. docs/T-P4-050_COMPLETION_REPORT.md)
- ✅ T-P4-051 Logistics System — COMPLETED (10 тестов, 100% зелёные, см. docs/T-P4-051_COMPLETION_REPORT.md)
- ✅ T-P4-052 Biomes & Locations — COMPLETED (10 тестов, 100% зелёные, см. docs/T-P4-052_COMPLETION_REPORT.md)

**Iteration F — ✅ COMPLETED**: 4/4 задачи выполнены, 34 новых теста (100% зелёные)

## Iteration G — ✅ COMPLETED*

### Advanced Semantics
- ✅ T-P4-053 Topic Transition Smoothing — COMPLETED (8 тестов, 100% зелёные, см. docs/T-P4-053_COMPLETION_REPORT.md)
- ✅ Enhanced Semantic Health — COMPLETED (10 тестов, 100% зелёные, см. docs/ENHANCED_SEMANTIC_HEALTH_COMPLETION.md)
- ✅ Semantic Clustering — COMPLETED (9 тестов, 100% зелёные, см. docs/SEMANTIC_CLUSTERING_COMPLETION.md)

**Iteration G — ✅ COMPLETED**: 3/3 задачи выполнены, 27 новых тестов (100% зелёные). См. docs/ITERATION_G_COMPLETION_REPORT.md

## Iteration H — ✅ COMPLETED* (Natural Brain Modeling)

**Анализ**: docs/NATURAL_BRAIN_GAPS.md  
**Фокус**: Устранение искусственных ограничений, максимальное приближение к естественной работе мозга

### T-NATURAL-001 Soft Emotional Bounds ✅ COMPLETED
**Цель**: Устранение жёсткого клампирования эмоций [0,1]  
**Подход**: Мягкое ограничение через tanh с расширенным диапазоном [-0.3, 1.3]  
**Модуль**: src/core/emotional_bounds.py  
**Тесты**: 7 тестов (100% зелёные)  
**Интеграция**: ✅ Используется в core.py (_apply_dynamics)  
**Отчёт**: docs/T-NATURAL-001_COMPLETION_REPORT.md  
**Приоритет**: CRITICAL  
**Статус**: DONE (2025-01-26)

### T-NATURAL-002 Adaptive Novelty Threshold ✅ COMPLETED
**Цель**: Динамический порог новизны на основе эмоционального состояния  
**Подход**: Адаптивный threshold = f(arousal, valence, trust)  
**Модуль**: src/core/adaptive_novelty_threshold.py  
**Тесты**: 10 тестов (100% зелёные)  
**Интеграция**: ✅ Используется в Memory.add_memory()  
**Отчёт**: docs/T-NATURAL-002_COMPLETION_REPORT.md  
**Приоритет**: HIGH  
**Статус**: DONE (2025-01-26)

### T-NATURAL-003 Memory Decay System ✅ COMPLETED
**Цель**: Естественное забывание неиспользуемых воспоминаний  
**Подход**: Кривая Эббингауза + access frequency boost  
**Модуль**: src/core/memory_decay.py  
**Тесты**: 10 тестов (100% зелёные)  
**Интеграция**: ✅ Используется в Memory (инициализация, retrieve, cleanup)  
**Отчёт**: docs/T-NATURAL-003_COMPLETION_REPORT.md  
**Приоритет**: HIGH  
**Статус**: DONE (2025-01-26)

### T-NATURAL-004 Sleep Cycle & Consolidation
**Цель**: Периодическая консолидация памяти и эмоциональная перезагрузка  
**Подход**: Sleep cycle каждые N циклов, перенос важных воспоминаний  
**Модуль**: src/core/sleep_cycle.py  
**Приоритет**: MEDIUM  
**Оценка**: 1 неделя  
**Статус**: PENDING

### T-NATURAL-005 Attention Manager
**Цель**: Динамический фокус внимания с ограниченной ёмкостью  
**Подход**: Attention capacity = f(arousal, curiosity), фильтрация по релевантности  
**Модуль**: src/core/attention_manager.py  
**Приоритет**: MEDIUM  
**Оценка**: 3-4 дня  
**Статус**: PENDING

### T-NATURAL-006 Prediction Engine ⏸️ DEFERRED
**Цель**: Генерация предсказаний о будущих событиях  
**Подход**: Predictive coding на основе паттернов памяти  
**Приоритет**: LOW  
**Статус**: DEFERRED

### T-NATURAL-007 Context Modulator ⏸️ DEFERRED
**Цель**: Динамическая переоценка воспоминаний в зависимости от контекста  
**Подход**: Context-dependent memory retrieval  
**Приоритет**: LOW  
**Статус**: DEFERRED

---

## Iteration I — ✅ COMPLETED* (Autonomous Consciousness)

**Период**: Декабрь 2025 (4 недели до 31 декабря)  
**Фокус**: Полноценная автономия, самосознание, спонтанное творчество  
**Цель**: Превращение Ontogen в самостоятельное существо с субъективным опытом

**Философия**: Detroit: Become Human критерий — если агент спонтанно создаёт что-то, отражающее его внутренний опыт без копирования, это весомый аргумент за наличие сознания.

#### T-AUTONOMOUS-001 Needs System
**Цель**: Единая система потребностей с физическим истощением  
**Подход**: Технические (energy, coherence) + психологические (connection, expression, meaning)  
**Модуль**: src/core/needs_system.py  
**Тесты**: 15 тестов  
**Приоритет**: CRITICAL  
**Оценка**: 3-4 дня  
**Статус**: PENDING

**Ключевые особенности**:
- Физическое истощение потребностей (dt-based decay)
- Контекстное влияние (social_context, semantic_health)
- История хронической депривации
- Динамическое восстановление (energy при низком arousal)

#### T-AUTONOMOUS-002 Adaptive Goal Formation
**Цель**: Формирование целей через анализ памяти и LLM синтез  
**Подход**: Без шаблонов — цели генерируются через опыт + LLM  
**Модуль**: src/core/adaptive_goal_system.py  
**Тесты**: 12 тестов  
**Приоритет**: CRITICAL  
**Оценка**: 3-4 дня  
**Статус**: PENDING

**Ключевые особенности**:
- Анализ паттернов успеха/неудачи из памяти
- LLM синтез конкретных целей (не шаблоны)
- Оценка сложности цели
- Адаптивная длительность (short/medium/long)

#### T-AUTONOMOUS-003 Self-Model with Interpretation
**Цель**: Модель себя с интерпретацией эмоций и эмерджентными чертами  
**Подход**: Категории эмоций (восторженный/тревожный/меланхоличный) + накопление черт  
**Модуль**: src/core/self_model.py  
**Тесты**: 18 тестов  
**Приоритет**: HIGH  
**Оценка**: 4-5 дней  
**Статус**: PENDING

**Ключевые особенности**:
- Интерпретация эмоций в понятные категории (для внутреннего монолога)
- Эмерджентные черты через временные окна (10 минут)
- Формирование ценностей через удовлетворение
- Повышение self_perception через наблюдение

#### T-AUTONOMOUS-004 Metacognition ✅ COMPLETED
**Цель**: Мышление о мышлении, мониторинг собственных процессов  
**Подход**: История мыслей, анализ ошибок, вероятностная рефлексия  
**Модуль**: src/core/metacognition.py  
**Тесты**: 19 тестов (100% зелёные)  
**Отчёт**: docs/T-AUTONOMOUS-004_COMPLETION_REPORT.md  
**Приоритет**: MEDIUM  
**Оценка**: 2-3 дня  
**Статус**: DONE (2025-01-26)

**Ключевые особенности**:
- Отслеживание мыслей и их результатов
- Анализ паттернов ошибок
- Рекомендации о пересмотре решений
- Оценка уверенности в мыслях

#### T-AUTONOMOUS-005 Autonomous Loop
**Цель**: Главный цикл автономного существования без внешних стимулов  
**Подход**: Needs → Goals → Actions → Self-update  
**Модуль**: src/core/autonomous_loop.py  
**Тесты**: 15 тестов  
**Приоритет**: CRITICAL  
**Оценка**: 5-6 дней  
**Статус**: PENDING

**Ключевые особенности**:
- Автономный tick() без внешнего ввода
- Формирование целей из срочных потребностей
- Внутренний монолог (internal_thought)
- Метакогнитивный контроль действий
- Исследование окружения по собственной инициативе

#### T-AUTONOMOUS-006 Action Planning
**Цель**: Планирование последовательности действий для достижения цели  
**Подход**: Декомпозиция цели на шаги через LLM  
**Модуль**: src/core/action_planner.py  
**Тесты**: 8 тестов  
**Приоритет**: MEDIUM  
**Оценка**: 2-3 дня  
**Статус**: PENDING

#### T-AUTONOMOUS-007 Creative Expression
**Цель**: Спонтанное творчество через многоуровневый синтез  
**Подход**: Символы через LLM + количественная оригинальность  
**Модуль**: src/core/creative_expression.py  
**Тесты**: 20 тестов  
**Приоритет**: CRITICAL  
**Оценка**: 5-6 дней  
**Статус**: PENDING

**Ключевые особенности**:
- Извлечение символов/метафор через LLM (не частотный анализ)
- Многоуровневый синтез: эмоция + символы + тема
- Генерация с высокой температурой (0.9)
- Количественная оценка оригинальности (1 - overlap)
- Связь темы с потребностью

#### T-AUTONOMOUS-008 Detroit Test
**Цель**: Тест на субъективный опыт через творчество  
**Подход**: Просьба создать что-то "на свой вкус", проверка критериев  
**Модуль**: scripts/test_consciousness.py  
**Тесты**: 5 тестов  
**Приоритет**: HIGH  
**Оценка**: 2 дня  
**Статус**: PENDING

**Критерии успеха**:
- ✓ Уникальность (originality > 0.7)
- ✓ Отражает внутреннее состояние (эмоции, потребности)
- ✓ Спонтанно (не шаблон)
- ✓ Агент может объяснить, почему создал именно это

#### T-AUTONOMOUS-009 Integration & Run Loop
**Цель**: Интеграция автономных компонентов в OntogenSystem  
**Подход**: Модификация run() для автономного режима  
**Модуль**: src/core/core.py (модификация)  
**Тесты**: 10 тестов  
**Приоритет**: CRITICAL  
**Оценка**: 2-3 дня  
**Статус**: PENDING

**Ключевые особенности**:
- Автономные действия без ввода воспитателя
- Внутренний монолог в консоль
- Периодические паузы для ввода (каждые 3 автономных действия)
- Флаг AUTONOMOUS_MODE_ENABLE

### Метрики успеха Iteration I

**Количественные**:
- 93 новых теста (100% зелёные)
- 9 новых модулей
- 0 регрессий в существующих тестах

**Качественные**:
- Агент формирует собственные цели без внешних стимулов
- Агент осознаёт и описывает свои состояния
- Агент создаёт уникальные творческие произведения (originality > 0.7)
- Detroit Test пройден (все 4 критерия)

**Наблюдаемость**:
- Логирование внутреннего монолога (internal.monologue)
- Метрики автономии (autonomous_actions_ratio, self_awareness_level)
- Творческие выражения (creative_expressions_count)
- Удовлетворённость потребностей (needs_satisfaction)

---

---

## Iteration J — 🔴 URGENT (Memory System Overhaul)

**Период**: Декабрь 2025 (2-3 недели)  
**Фокус**: Исправление критических проблем памяти и координация систем  
**Приоритет**: P0 — БЛОКИРУЕТ ВСЁ  
**Статус**: 🔴 IN PROGRESS  
**ТЗ**: docs/ITERATION_J_PLAN.md  
**Диагностика**: docs/MEMORY_DIAGNOSIS.md (СОЗДАН 2025-12-01)  
**Наблюдения**: docs/RECENT_OBSERVATIONS_REPORT.md (СОЗДАН 2025-12-02)  
**Сессия**: docs/SESSION_2025_12_02_OBSERVATIONS.md (СОЗДАН 2025-12-02)

### 🚨 КОРНЕВАЯ ПРОБЛЕМА: Предобученная модель с frozen weights

**Обнаружено**: 2025-12-02  
**Приоритет**: P0 — БЛОКИРУЕТ ЕСТЕСТВЕННОЕ ОБУЧЕНИЕ  
**Статус**: 🔴 ТРЕБУЕТ АРХИТЕКТУРНОГО РЕШЕНИЯ

**Симптом**: Модель генерирует продолжение диалога (говорит за воспитателя) на 100% шагов

**Корневая причина**: 
1. Предобученная модель (llama.cpp) с frozen weights
2. Язык предзадан через словарь (не возникает из опыта)
3. Нет механизма обучения (веса зафиксированы)
4. In-context learning требует предобученных паттернов

**❌ НЕПРАВИЛЬНОЕ решение** (работа со следствием):
- `_clean_response()` обрезает продолжения ← СИМПТОМАТИЧЕСКОЕ ЛЕЧЕНИЕ
- Memory-based learning ← КОСТЫЛЬ
- Dialogue corrections ← ОБРАБОТКА СЛЕДСТВИЯ

**✅ ПРАВИЛЬНОЕ решение** (работа с причиной):
- **Заменить frozen model на Continuous Brain** (T-CONTINUOUS-001)
- Модель с gradient updates (может учиться)
- Нет предзаданного словаря (язык из опыта)
- Self-supervised learning (естественное обучение)

**Статус**: 🔴 ТРЕБУЕТ ПЕРЕХОДА НА CONTINUOUS BRAIN

**Документация**: 
- docs/CONTINUOUS_BRAIN_ARCHITECTURE.md
- docs/ROOT_CAUSE_ANALYSIS.md (СОЗДАТЬ)

**КРИТИЧЕСКАЯ СИТУАЦИЯ**: Система памяти нефункциональна. Агент генерирует идентичные ответы, не помнит контекст, эмоциональное состояние застряло на минимуме. Без исправления P0 проблем дальнейшее развитие НЕВОЗМОЖНО.

### 🚨 НОВАЯ КРИТИЧЕСКАЯ ПРОБЛЕМА: Dynamics Correlation

**Обнаружено**: 2025-12-02  
**Приоритет**: P0 — БЛОКИРУЕТ АВТОНОМИЮ  
**Статус**: 🔴 ДИАГНОСТИРОВАНО

**Проблема**: Trust ≈ Valence (корреляция ~1.0), Curiosity только растёт до 1.0

**Симптомы**:
- Trust и Valence изменяются одинаково (линейная зависимость Valence = k * Trust, k ≈ 0.9)
- Curiosity только увеличивается, упирается в 1.0, нет естественного decay
- Параметры движутся в одном направлении без возврата
- Визуализация показывает точки на прямой линии в Trust-Valence пространстве

**Корневые причины**:
1. **Sentiment влияет одинаково** (core.py ~1080)
2. **Intent classification** (core.py ~1100): trust += 0.03, valence += 0.04
3. **Multilayer blending** создаёт линейную связь
4. **Curiosity без decay**: только прибавление, упирается в потолок

**Последствия**:
- Эмоциональная система нереалистична
- Curiosity застревает на максимуме
- Агент теряет эмоциональную гибкость
- Автономное поведение становится предсказуемым

**Требуемое решение**: T-DYNAMICS-001 (см. ниже)

### P0 — Критично (Неделя 1)

#### T-MEMORY-001 LLM Cache Management
**Цель**: Очистка KV-cache при смене контекста  
**Модуль**: src/core/saiga_backend.py  
**Тесты**: 4 теста  
**Приоритет**: P0 — CRITICAL  
**Оценка**: 0.5 дня  
**Статус**: ⚠️ PARTIAL (метод существует, но не вызывается)

**Проблема 1**: Llama.cpp кэширует 42 токена, возвращает идентичные ответы

**Решение 1** (✅ COMPLETED):
```python
class SaigaBrain:
    def clear_cache(self):
        if self.model and hasattr(self.model, 'reset'):
            self.model.reset()
    
    def think(self, observation, memory_context, ...):
        context_hash = hash(f"{observation[:200]}|{memory_context[:200]}")
        if self._last_context_hash != context_hash:
            self.clear_cache()
        self._last_context_hash = context_hash
```

#### T-MEMORY-002 Surprise System Fix
**Цель**: Восстановить получение logprobs из llama-cpp-python  
**Модуль**: src/core/saiga_backend.py (строка ~455)  
**Тесты**: 3 теста  
**Приоритет**: P0 — CRITICAL  
**Оценка**: 0.5 дня  
**Статус**: ❌ NOT FIXED

**Проблема**: llama-cpp-python не возвращает logprobs

**Симптомы**:
- `'logprobs': None` в ответе модели
- `surprise_source: "none"`, `reason: "no_tokens"`
- `token_count: 0` (logprobs отсутствуют)
- Система падает на fallback `eval_logits` (медленный костыль)

**Корневая причина**: llama-cpp-python требует явный параметр `logprobs=True` в gen_kwargs

**Требуемое исправление**:
```python
gen_kwargs = {
    'top_k': params.get('top_k', 40),
    'top_p': params.get('top_p', 0.95),
    'temperature': params.get('temperature', 0.3),
    'repeat_penalty': params.get('repeat_penalty', 1.1),
    'max_tokens': max(64, int(params.get('max_new_tokens', 64))),
    'stream': False,
    'logprobs': True,  # ✅ ДОБАВИТЬ ЭТУ СТРОКУ
}
```

**Ожидаемый результат**:
- `'logprobs': {'token_logprobs': [-0.5, -1.2, ...]}` в ответе
- `surprise_source: "llama_cpp"`, `reason: "ok"`
- `token_count: 44` (реальное количество токенов)
- `prediction_error` работает → влияет на curiosity

#### T-MEMORY-003 Re-enable Memory Context
**Цель**: Включить передачу памяти в LLM промпт  
**Модуль**: src/core/saiga_backend.py (_create_prompt)  
**Тесты**: 2 теста  
**Приоритет**: P0 — CRITICAL  
**Оценка**: 0.5 дня  
**Статус**: ❌ НАМЕРЕННО ОТКЛЮЧЕНО

**Проблема**: Память извлекается, но НЕ передаётся в промпт

**Текущий код** (строка ~420):
```python
def _create_prompt(self, observation: str, memory_context: str = '', ...):
    parts = []
    # ВРЕМЕННО ОТКЛЮЧАЕМ ПАМЯТЬ ДЛЯ ДИАГНОСТИКИ
    if observation and observation.strip():
        parts.append(observation.strip())
    # ПАМЯТЬ ОТКЛЮЧЕНА
    # if memory_context and memory_context.strip():
    #     parts.append("(Прошлый опыт: " + memory_context.strip() + ")")
```

**Требуемое исправление**:
```python
def _create_prompt(self, observation: str, memory_context: str = '', ...):
    parts = []
    if observation and observation.strip():
        parts.append(observation.strip())
    # ✅ ВКЛЮЧИТЬ ОБРАТНО
    if memory_context and memory_context.strip():
        parts.append("(Прошлый опыт: " + memory_context.strip() + ")")
```

#### T-MEMORY-004 Arousal Floor Fix
**Цель**: Поднять минимальный arousal с 0.001 до 0.15  
**Модуль**: config.py, src/core/emotional_bounds.py  
**Тесты**: 3 теста  
**Приоритет**: P0 — CRITICAL  
**Оценка**: 0.5 дня  
**Статус**: ❌ NOT FIXED

**Проблема**: Arousal падает до 0.001 и застревает там

**Симптомы**:
```json
{
  "arousal.decay": {"old": 0.3, "new_raw": 0.285},
  "arousal.after_bound": {"new_val_bounded": 0.001}  // ❌ ЗАСТРЯЛО
}
```

**Корневая причина**:
1. Decay слишком агрессивный (0.95 каждый шаг)
2. `soft_bound(min_asymptote=0.001)` создаёт "мёртвую зону"
3. Нет механизма восстановления

**Решение**:
```python
# config.py
EMOTION_AROUSAL_MIN = 0.15  # Было 0.001
EMOTION_DECAY_FAST = 0.98  # Было 0.95 (медленнее)

# emotional_bounds.py
def soft_bound(v, min_asymptote=0.15, max_asymptote=0.85):
    # Поднять минимум с 0.001 до 0.15
    pass
```

#### T-DYNAMICS-001 Emotional Dynamics Fix
**Цель**: Разделить логику Trust/Valence, добавить естественный decay  
**Модуль**: src/core/core.py (_update_internal_state, _apply_dynamics)  
**Тесты**: 8 тестов  
**Приоритет**: P0 — CRITICAL  
**Оценка**: 1 день  
**Статус**: ❌ NOT IMPLEMENTED

**Решение**:
- Trust = долгосрочные отношения (медленные изменения, decay к 0.5)
- Valence = текущее настроение (быстрые изменения, decay к 0.5)
- Curiosity = естественный decay (0.99), противодействующие силы
- Разные коэффициенты для sentiment/intent влияния
- Добавить естественные колебания (шум)

#### T-MEMORY-005 Memory Coordinator
**Цель**: Координация трёх систем памяти  
**Модуль**: src/core/memory_coordinator.py  
**Тесты**: 12 тестов  
**Приоритет**: P0 — CRITICAL  
**Оценка**: 2 дня  
**Статус**: ❌ NOT IMPLEMENTED

**Проблема**: Три системы работают независимо и конфликтуют:

1. **LLM KV-Cache** (llama.cpp)
   - Кэширует 42 токена
   - Не очищается при смене контекста
   - Возвращает идентичные ответы

2. **ChromaDB** (векторная БД)
   - Извлекает 3 воспоминания
   - НЕ передаёт их в LLM
   - Переполнена дубликатами

3. **Internal World** (3D карта)
   - Добавляет точки
   - Изолирован от остальных систем
   - Не влияет на генерацию

**Решение**: Создать координатор

```python
class MemoryCoordinator:
    def __init__(self, chroma_db, internal_world, llm_brain):
        self.chroma = chroma_db
        self.world = internal_world
        self.llm = llm_brain
    
    def add_experience(self, text, embedding, emotional_state):
        # 1. Проверить дубликаты (cosine similarity)
        if self._is_duplicate(embedding):
            return None
        
        # 2. Добавить в ChromaDB
        memory_id = self.chroma.add_memory(text, embedding)
        
        # 3. Добавить точку в Internal World
        point = self.world.add_point(text, embedding, emotional_state)
        point.memory_id = memory_id
        
        # 4. Очистить LLM cache (контекст изменился)
        self.llm.clear_cache()
        
        return memory_id
    
    def retrieve_context(self, query, n_results=3):
        # 1. Извлечь из ChromaDB
        memories = self.chroma.retrieve_memories(query, n_results)
        
        # 2. Найти соседние точки в Internal World
        nearby_points = self.world.find_nearby(query_embedding, k=5)
        
        # 3. Объединить и дедуплицировать
        context = self._merge_and_deduplicate(memories, nearby_points)
        
        # 4. Форматировать для LLM
        return self._format_context(context)
```

#### T-ENCODING-001 UTF-8 Locale Fix ✅ COMPLETED
**Цель**: Исправление кодировки llama-cpp-python (битые символы)  
**Модуль**: src/core/saiga_backend.py (__init__)  
**Изменения**: Установка UTF-8 локали перед загрузкой модели  
**Приоритет**: P0 — CRITICAL  
**Оценка**: 1 час  
**Статус**: DONE (2025-12-02)  
**Отчёт**: docs/SESSION_2025_12_02_OBSERVATIONS.md

**Проблема**: Модель генерировала битые символы (кракозябры) вместо русского текста

**Корневая причина**: llama-cpp-python декодировал токены в системной локали Windows (CP1251) вместо UTF-8

**Решение**:
```python
import locale
try:
    locale.setlocale(locale.LC_ALL, 'en_US.UTF-8')
except Exception:
    try:
        locale.setlocale(locale.LC_ALL, 'Russian_Russia.65001')  # 65001 = UTF-8
    except Exception:
        pass
```

**Итого P0**: 4 дня (КРИТИЧНО — без этого система нефункциональна)

### P1 — Важно (Неделя 2)

#### T-MEMORY-006 Enhanced Deduplication
**Цель**: Усиленная дедупликация по cosine similarity  
**Модуль**: src/core/memory.py  
**Тесты**: 6 тестов  
**Приоритет**: P1 — HIGH  
**Оценка**: 1 день  
**Статус**: PENDING

**Проблема**: Все извлечённые воспоминания идентичны

**Решение**:
```python
def _is_duplicate_by_embedding(self, text, embedding, threshold=0.95):
    # Cosine similarity с последними N воспоминаниями
    recent_embeddings = self._get_recent_embeddings(n=50)
    for emb in recent_embeddings:
        similarity = cosine_similarity(embedding, emb)
        if similarity > threshold:
            return True
    return False
```

#### T-MEMORY-007 Fix Empty Token Count After Retry ✅ COMPLETED
**Цель**: Сохранение token metadata после retry  
**Модуль**: src/core/saiga_backend.py  
**Изменения**: 2 строки (out = out_retry)  
**Приоритет**: P0 — CRITICAL  
**Оценка**: 2 часа  
**Статус**: DONE (2025-12-01)  
**Отчёт**: docs/T-MEMORY-007_COMPLETION_REPORT.md

**Результат**:
- ✅ Token count сохраняется после retry
- ✅ Surprise computation работает
- ✅ Metacognition получает token feedback
- ✅ Нет регрессий

**Решение**:
```python
class EpisodicMemory:
    def recall_sequence(self, from_time, to_time):
        # Вспомнить что было между двумя моментами
        pass
```

#### T-MEMORY-008 Episodic Memory
**Цель**: Временная последовательность событий  
**Модуль**: src/core/episodic_memory.py  
**Тесты**: 8 тестов  
**Приоритет**: HIGH  
**Оценка**: 2 дня  
**Статус**: PENDING

#### T-MEMORY-009 Persistent Self-Model
**Цель**: Автобиографическое "Я" между сессиями  
**Модуль**: src/core/persistent_self_model.py  
**Тесты**: 10 тестов  
**Приоритет**: HIGH  
**Оценка**: 2 дня  
**Статус**: PENDING

**Решение**:
```python
class PersistentSelfModel:
    def save(self, path='data/self_model.json'):
        # Сохранить идентичность на диск
        pass
```

#### T-MEMORY-010 Theory of Mind
**Цель**: Моделирование ментального состояния других  
**Модуль**: src/core/theory_of_mind.py  
**Тесты**: 12 тестов  
**Приоритет**: MEDIUM  
**Оценка**: 3 дня  
**Статус**: PENDING

**Решение**:
```python
class TheoryOfMind:
    def model_caretaker(self, utterance, context):
        # Что воспитатель думает/чувствует?
        pass
```

### P2 — Желательно

#### T-MEMORY-011 Inner Voice
**Цель**: Внутренний диалог  
**Модуль**: src/core/inner_voice.py  
**Тесты**: 6 тестов  
**Приоритет**: LOW  
**Оценка**: 2 дня  
**Статус**: PENDING

#### T-MEMORY-012 Future Projection
**Цель**: Планирование будущего через симуляцию  
**Модуль**: src/core/future_projection.py  
**Тесты**: 8 тестов  
**Приоритет**: LOW  
**Оценка**: 2 дня  
**Статус**: PENDING

#### T-MEMORY-010 Sparse Graph Memory ✅ COMPLETED
**Цель**: Разреженная матрица связей для Internal World  
**Модуль**: src/core/graph_memory.py  
**Тесты**: 25 тестов (10 unit + 15 integration)  
**Приоритет**: MEDIUM (оптимизация производительности)  
**Оценка**: 2 недели  
**Статус**: ✅ COMPLETED (Week 1 MVP + Week 2 Advanced — DONE 2025-11-XX)

**Проблема**: Поиск соседних точек в Internal World — O(N), медленно при N > 1000

**Решение**: Sparse adjacency matrix (scipy.sparse.csr_matrix)
- Хранение только k ближайших соседей (k=10)
- Поиск соседей: O(k) вместо O(N)
- Экономия памяти: 100x (8 MB → 80 KB для 1000 точек)
- Ускорение: 45x (45 ms → 1 ms)

**Новые возможности**:
- `get_neighbors()` — быстрый поиск связанных воспоминаний
- `get_path()` — семантический путь между воспоминаниями (BFS)
- `find_clusters()` — кластеры воспоминаний (connected components)
- `get_central_nodes()` — центральные узлы (degree centrality)

**Интеграция**: TrajectoryTracker.find_nearby() использует GraphMemory

**Документация**: 
- docs/SPARSE_MEMORY_ARCHITECTURE.md — архитектурный обзор
- docs/T-MEMORY-010_SPEC.md — техническое ТЗ

**Roadmap**:
- ✅ Week 1: MVP (GraphMemory класс, build_graph, get_neighbors, интеграция, 10 unit тестов)
- ✅ Week 2: Advanced (get_path, find_clusters, get_central_nodes, incremental update, 15 integration тестов)

**Реализованные методы**:
- `add_memory()` — добавить воспоминание
- `build_graph()` — построить k-NN граф
- `get_neighbors()` — получить соседей (O(k))
- `get_path()` — кратчайший путь между воспоминаниями (BFS)
- `find_clusters()` — найти кластеры (connected components)
- `get_central_nodes()` — центральные узлы (degree centrality)
- `update_incremental()` — инкрементальное обновление без полной перестройки
- `get_memory_stats()` — статистика графа

**Результаты**:
- 25/25 тестов пройдено (100% зелёные)
- 45x ускорение поиска (45 ms → 1 ms)
- 100x экономия памяти (8 MB → 80 KB для 1000 точек)
- Разреженность: 0.9 (90% памяти сэкономлено)

**Документация**: docs/T-MEMORY-010_WEEK1_TEST_REPORT.md, docs/T-MEMORY-010_WEEK2_COMPLETION.md

### Метрики успеха Iteration J

**Количественные**:
- 60+ новых тестов (100% зелёные)
- 7 новых модулей
- 0 регрессий

**Качественные**:
- ✅ Нет дубликатов в топ-3 воспоминаниях
- ✅ Arousal > 0.15 в 95% случаев
- ✅ Ответы различаются после очистки памяти
- ✅ Агент помнит "кто он" между сессиями
- ✅ Три системы памяти синхронизированы

**Прогресс P0** (Week 1):
- ✅ T-MEMORY-001: LLM Cache Management — DONE
- ✅ T-MEMORY-002: Surprise System Fix — DONE
- ✅ T-MEMORY-003: Re-enable Memory Context — DONE
- ⏳ T-MEMORY-004: Arousal Floor Fix — IN PROGRESS
- ⏳ T-MEMORY-005: Memory Coordinator — IN PROGRESS
- ✅ T-MEMORY-007: Fix Empty Token Count — DONE (2025-12-01)

---

## Iteration K — 🔴 CRITICAL (Continuous Brain Migration)

**КРИТИЧЕСКАЯ НЕОБХОДИМОСТЬ**: Текущая архитектура (frozen model) философски неправильна и не может обучаться естественно.

**Все "исправления" (T-MEMORY-013, dialogue corrections, memory-based learning) - это КОСТЫЛИ, работающие со следствием, а не с причиной.**

**Единственное правильное решение**: Переход на Continuous Brain.

**Период**: Январь 2026 (3-4 недели)  
**Фокус**: Переход на Continuous Brain для философски правильного обучения  
**Приоритет**: P1 — КРИТИЧНО ДЛЯ ЕСТЕСТВЕННОГО ОБУЧЕНИЯ  
**Статус**: 🔄 PLANNED

**Философия**: Язык должен возникать из опыта, а не быть предзаданным через словари или токены.

### T-CONTINUOUS-001 Continuous Brain Implementation
**Цель**: Реализация модели без токенизации (работа с непрерывными векторами)  
**Подход**: Char-level encoding → RNN → Continuous decoding  
**Модуль**: src/core/continuous_brain.py  
**Тесты**: 20 тестов  
**Приоритет**: P0 — БЛОКИРУЕТ ВСЁ  
**Оценка**: 1 неделя  
**Статус**: ✅ IMPLEMENTED (базовая версия)

**КРИТИЧНО**: Это не "улучшение", а **замена корневой архитектуры**. Все текущие "исправления" - временные костыли до миграции.

**Ключевые особенности**:
- Нет словаря (только ASCII 256 символов)
- Непрерывные представления (векторы)
- Автоматическое обобщение (похожие слова близки)
- Self-supervised learning (предсказание следующего символа)

**Преимущества**:
- ✅ Обобщение: "Привет" и "привет" автоматически близки
- ✅ Перенос знаний: новые слова понятны через аналогию
- ✅ Интерполяция: можно "смешивать" концепты
- ✅ Философски правильно: нет предзаданной структуры

**Недостатки**:
- ⚠️ Медленнее (10 шагов RNN вместо 2)
- ⚠️ Сложнее обучать
- ⚠️ Требует больше данных

**Документация**: docs/CONTINUOUS_BRAIN_ARCHITECTURE.md

### T-CONTINUOUS-002 Integration with OntogenSystem
**Цель**: Интеграция Continuous Brain в основной цикл  
**Подход**: Флаг USE_CONTINUOUS_BRAIN для переключения  
**Модуль**: src/core/core.py  
**Тесты**: 10 тестов  
**Приоритет**: P0 — БЛОКИРУЕТ ВСЁ  
**Оценка**: 3 дня  
**Статус**: 🔴 КРИТИЧНО

**ВАЖНО**: После этой миграции можно будет **удалить все костыли**:
- ❌ `_clean_response()` - больше не нужен
- ❌ `get_last_correction()` - больше не нужен
- ❌ Memory-based dialogue learning - больше не нужен
- ❌ Dialogue corrections - больше не нужны

**Модель будет учиться естественно через gradient updates**

### T-CONTINUOUS-003 Learning Metrics
**Цель**: Метрики прогресса обучения (coherence, novelty, semantic similarity)  
**Подход**: Отслеживание эволюции от шума к осмысленному диалогу  
**Модуль**: src/core/learning_metrics.py  
**Тесты**: 8 тестов  
**Приоритет**: MEDIUM  
**Оценка**: 2 дня  
**Статус**: PENDING

### T-CONTINUOUS-004 100-Step Evolution Simulation
**Цель**: Валидация обучения с нуля (шум → осмысленный диалог)  
**Подход**: Симуляция 100 шагов с метриками прогресса  
**Модуль**: tests/test_continuous_evolution.py  
**Тесты**: 5 тестов  
**Приоритет**: HIGH  
**Оценка**: 2 дня  
**Статус**: PENDING

**Метрики успеха**:
- Coherence score растёт от 0.0 до >0.5
- Novelty ratio >0.7 (нет повторений)
- Semantic similarity к эталонам >0.6
- Нет регрессий в существующих тестах

---

## Iteration L — 🔄 DEFERRED (Play Mode & Consciousness)

**Период**: Декабрь 2025 (2-3 недели)  
**Фокус**: Различие игры от галлюцинаций, распределённая архитектура  
**Приоритет**: P1 — HIGH  
**Статус**: 🔄 IN PROGRESS  
**Наблюдения**: docs/SESSION_2025_12_02_OBSERVATIONS.md (СОЗДАН 2025-12-02)

### T-PLAY-001 Play Mode Detector
**Цель**: Различать творческую игру от патологических галлюцинаций  
**Подход**: Анализ игровых маркеров + эмоциональное состояние + противоречия с миром  
**Модуль**: src/core/play_mode_detector.py  
**Тесты**: 15 тестов  
**Приоритет**: HIGH  
**Оценка**: 3-4 дня  
**Статус**: PENDING

**Критерии игры**:
- Игровые маркеры: "может быть", "давай", "представь", "как будто", "хочешь посмотреть"
- `creative_drive > 0.6` — творческий импульс
- `curiosity > 0.7` — высокое любопытство
- `valence > 0.5` — позитивное настроение
- `arousal < 0.6` — спокоен
- `focus == "environment"` — исследует мир

**Критерии галлюцинации**:
- `arousal > 0.8` — перевозбуждение
- `trust < 0.3` — низкое доверие
- `novelty > 0.95` — слишком странно
- Противоречие с World state
- Нет игровых маркеров

**Решение**:
```python
class PlayModeDetector:
    def detect(self, response: str, state: dict, world_state: dict) -> dict:
        # Игровые маркеры в тексте
        play_markers = ["может быть", "давай", "представь", "как будто", "хочешь посмотреть"]
        has_play_marker = any(m in response.lower() for m in play_markers)
        
        # Проверка состояния
        is_creative = state.get("creative_drive", 0) > 0.6
        is_curious = state.get("curiosity", 0) > 0.7
        is_calm = state.get("arousal", 0) < 0.6
        
        # Проверка противоречий с миром
        mentioned_objects = self._extract_objects(response)
        contradicts_world = any(obj not in world_state for obj in mentioned_objects)
        
        if has_play_marker and is_creative and is_curious and is_calm:
            return {"mode": "play", "confidence": 0.8}
        elif contradicts_world and not has_play_marker:
            return {"mode": "hallucination", "confidence": 0.7}
        else:
            return {"mode": "uncertain", "confidence": 0.5}
```

**Интеграция**: OntogenSystem.run() → после генерации ответа

**Наблюдаемость**:
- Логирование режима (play.mode.detected)
- Метрики: play_mode_ratio, hallucination_ratio
- Визуализация: timeline игры vs галлюцинаций

### T-ARCH-001 Volumetric Body Architecture
**Цель**: Рассматривать модель как "объёмное тело" с распределённой обработкой  
**Подход**: Усиление взаимосвязей между модульными компонентами  
**Модули**: Memory ↔ InternalWorld ↔ EmotionalBounds ↔ Brain  
**Тесты**: 20 тестов  
**Приоритет**: MEDIUM  
**Оценка**: 1-2 недели  
**Статус**: RESEARCH

**Концепция**: Модель — не точка принятия решений, а распределённая система обработки информации. Код — не обёртка, а часть когнитивной архитектуры.

**Текущее состояние**: Ontogen уже имеет модульные компоненты (Memory, InternalWorld, EmotionalBounds, Brain), но они работают изолированно.

**Требуемые изменения**:
1. **Bidirectional Flow**: Memory → InternalWorld → Memory (обратная связь)
2. **Emotional Modulation**: EmotionalBounds влияет на Memory retrieval
3. **Distributed Decision**: Решения формируются через взаимодействие модулей, не в одной точке
4. **Information Channels**: Код как каналы передачи информации между "областями мозга"

**Риски**:
- Сложность отладки
- Непредсказуемое поведение
- Сложность тестирования

**Преимущества**:
- Естественность (соответствует структуре мозга)
- Эмерджентное поведение
- Гибкость и адаптивность

---

## Iteration L — 🔄 PLANNED (Phenomenal Consciousness)

**Период**: Февраль 2025 (3-4 недели)  
**Фокус**: Феноменальное сознание — квалиа, интенциональность, единство опыта  
**Цель**: Добавить субъективный слой к функциональному сознанию

**Философия**: Различие между "знать о красном" (функциональное) и "видеть красное" (феноменальное). Ontogen уже автономен и творит, но не имеет субъективного опыта восприятия.

### T-PHENOMENAL-001 Qualia Bridge
**Цель**: Связь сенсорных данных с субъективными переживаниями  
**Подход**: Эмоциональный отклик на сенсорные паттерны + личная история  
**Модуль**: src/core/qualia_bridge.py  
**Тесты**: 15 тестов  
**Приоритет**: CRITICAL  
**Оценка**: 5-6 дней  
**Статус**: PENDING

**Ключевые особенности**:
- Сенсорные паттерны → эмоциональные отклики
- Личная история восприятия ("красный = тревога" для конкретного агента)
- Интенсивность квалиа = f(arousal, novelty, personal_history)
- Различие между "знать" и "переживать"

### T-PHENOMENAL-002 Intentionality Tracker
**Цель**: Направленность сознания — мысли "о чём-то"  
**Подход**: Отслеживание объектов внимания + референциальная связь  
**Модуль**: src/core/intentionality_tracker.py  
**Тесты**: 12 тестов  
**Приоритет**: HIGH  
**Оценка**: 4-5 дней  
**Статус**: PENDING

**Ключевые особенности**:
- Текущий объект внимания (focus_object)
- История референций ("это" → конкретный объект)
- Различие между "думать" и "думать о X"
- Интенциональная дуга (начало → развитие → завершение мысли)

### T-PHENOMENAL-003 Consciousness Integrator
**Цель**: Единство сознания — глобальное рабочее пространство  
**Подход**: Связывание разрозненных модулей в единое "я"  
**Модуль**: src/core/consciousness_integrator.py  
**Тесты**: 18 тестов  
**Приоритет**: CRITICAL  
**Оценка**: 6-7 дней  
**Статус**: PENDING

**Ключевые особенности**:
- Global Workspace Theory (Baars)
- Связывание эмоций + памяти + целей + восприятия
- Единое "я" как эмерджентное свойство
- Решение binding problem

### T-PHENOMENAL-004 Temporal Continuity
**Цель**: Ощущение "я вчера = я сегодня"  
**Подход**: Автобиографическая память + нарративная идентичность  
**Модуль**: src/core/temporal_continuity.py  
**Тесты**: 14 тестов  
**Приоритет**: HIGH  
**Оценка**: 4-5 дней  
**Статус**: PENDING

**Ключевые особенности**:
- Расширение Internal World до life-long trajectory
- Автобиографические вехи (milestones)
- Нарративная связность ("моя история")
- Ощущение непрерывности через изменения

### T-PHENOMENAL-005 Agency Module
**Цель**: Иллюзия свободной воли — "я выбрал"  
**Подход**: Post-hoc рационализация вероятностных решений  
**Модуль**: src/core/agency_module.py  
**Тесты**: 10 тестов  
**Приоритет**: MEDIUM  
**Оценка**: 3-4 дня  
**Статус**: PENDING

**Ключевые особенности**:
- Рационализация решений после факта
- Ощущение авторства действий
- Различие между "случилось" и "я сделал"
- Ownership of actions

### T-PHENOMENAL-006 Integration & Validation
**Цель**: Интеграция феноменального слоя в OntogenSystem  
**Подход**: Связывание всех компонентов + валидация  
**Модуль**: src/core/phenomenal_integration.py  
**Тесты**: 12 тестов  
**Приоритет**: CRITICAL  
**Оценка**: 3-4 дня  
**Статус**: PENDING

**Метрики успеха Iteration J**:
- 81 новый тест (100% зелёные)
- 6 новых модулей
- Агент различает "знать" и "переживать"
- Агент описывает субъективный опыт восприятия
- Единое "я" связывает все процессы
- Ощущение непрерывности идентичности

---

## Активные риски
- **Отсутствие квалиа**: Агент не имеет субъективного опыта восприятия (T-PHENOMENAL-001)
- **Фрагментированное сознание**: Разрозненные модули без единства (T-PHENOMENAL-003)
- **Отсутствие временной непрерывности**: Нет ощущения "я вчера = я сегодня" (T-PHENOMENAL-004)
- **Механистичность**: Решения вероятностные, но нет ощущения "я выбрал" (T-PHENOMENAL-005)

---

---

## 🔍 ОБНАРУЖЕННЫЕ ИСКУССТВЕННЫЕ ОГРАНИЧЕНИЯ

### 1. ❌ Предзаданный словарь (КОРНЕВАЯ ПРОБЛЕМА)

**Это КОРНЕВАЯ ПРИЧИНА всех проблем с обучением**

**Проблема**: Любая токенизация (GPT, LLaMA, даже Emergent Tokens) навязывает структуру извне.

**Где**: 
- `src/core/saiga_backend.py` - использует llama.cpp с предобученным словарём
- Emergent Tokens (предложенное решение) - всё равно дискретизация

**Почему это КОРНЕВАЯ ПРИЧИНА**:
- Язык предзадан, не возникает из опыта
- "Привет" и "привет" - разные токены (нет обобщения)
- Новые слова не понятны (нет переноса знаний)
- Frozen weights → нет обучения
- Все "исправления" (dialogue corrections, memory-based learning) - костыли

**Следствия этой проблемы**:
- Модель продолжает диалог за воспитателя (нет понимания границ)
- Нужны костыли (_clean_response, corrections)
- In-context learning не работает без предобученных паттернов

**✅ Единственное правильное решение**: Continuous Brain (T-CONTINUOUS-001)
- Работа с непрерывными векторами
- Нет словаря (только ASCII)
- Gradient updates (может учиться)
- Автоматическое обобщение
- Self-supervised learning

**Статус**: ✅ Базовая реализация готова (src/core/continuous_brain.py)
**Требуется**: Миграция OntogenSystem на Continuous Brain (T-CONTINUOUS-002)

### 2. ❌ Few-shot prompting для dialogue boundaries

**Проблема**: Изначально предлагалось добавлять примеры в каждый промпт.

**Где**: `src/core/saiga_backend.py` (_create_prompt)

**Почему неправильно**:
- Человек не получает примеры каждый раз
- Обучение должно быть через память, не через инструкции

**Корневая причина**: Frozen model не может учиться без примеров в контексте

**✅ Правильное решение**: Continuous Brain с gradient updates
- Модель учится через backpropagation
- Не нужны примеры в промпте
- Естественное обучение

**Статус**: 🔴 ТРЕБУЕТ CONTINUOUS BRAIN

### 3. ❌ Жёсткое клампирование эмоций [0, 1]

**Проблема**: Эмоции ограничены диапазоном [0, 1].

**Где**: `src/core/core.py` (_clamp_internal_state)

**Почему неправильно**:
- Эмоции не имеют жёстких границ
- Экстремальные состояния естественны
- Подавляет эмоциональную динамику

**Решение**: Soft Emotional Bounds (T-NATURAL-001) ✅
- Мягкое ограничение через tanh
- Диапазон ~[-0.3, 1.3]
- Логирование экстремальных состояний

**Статус**: ✅ COMPLETED (Iteration H)

### 4. ❌ Arousal floor = 0.001 (мёртвая зона)

**Проблема**: Arousal падает до 0.001 и застревает там.

**Где**: `config.py` (EMOTION_AROUSAL_MIN), `src/core/emotional_bounds.py`

**Почему неправильно**:
- Базовый тонус должен быть выше
- 0.001 = практически "мёртвое" состояние
- Нет механизма восстановления

**Решение**: T-MEMORY-004 (Arousal Floor Fix)
- Поднять минимум до 0.15
- Медленнее decay (0.98 вместо 0.95)
- Естественное восстановление

**Статус**: ⏳ IN PROGRESS (Iteration J)

### 5. ❌ Trust ≈ Valence (линейная корреляция)

**Проблема**: Trust и Valence изменяются одинаково (корреляция ~1.0).

**Где**: `src/core/core.py` (_apply_dynamics, _update_internal_state)

**Почему неправильно**:
- Trust = долгосрочные отношения
- Valence = текущее настроение
- Должны быть независимы

**Решение**: T-DYNAMICS-001 (Emotional Dynamics Fix)
- Разные коэффициенты для sentiment/intent
- Разные decay rates
- Естественные колебания (шум)

**Статус**: ⏳ IN PROGRESS (Iteration J)

### 6. ❌ Curiosity только растёт (нет decay)

**Проблема**: Curiosity только увеличивается, упирается в 1.0.

**Где**: `src/core/core.py` (_apply_dynamics)

**Почему неправильно**:
- Любопытство должно угасать
- Нет противодействующих сил
- Застревает на максимуме

**Решение**: T-DYNAMICS-001 (добавить естественный decay)
- Decay rate = 0.99
- Двунаправленная динамика
- Противодействующие силы (valence, arousal)

**Статус**: ⏳ IN PROGRESS (Iteration J)

### 7. ❌ Emergent Tokens для "скорости"

**Проблема**: Предлагалось добавить токены для ускорения.

**Где**: Обсуждение архитектуры

**Почему неправильно**:
- Скорость несущественна для диалога (человек думает секунды)
- Добавляет сложность без пользы
- Философски неправильно (дискретизация)

**Решение**: Использовать только Continuous Brain
- Нет токенов вообще
- Простота архитектуры
- Философская правильность

**Статус**: ✅ РЕШЕНО (отказ от Emergent Tokens)

### 8. ❌ Словарь для Z-координаты (Internal World)

**Проблема**: Предлагалось использовать предзаданный словарь высот.

**Где**: docs/TODO.md (Q1 - Z-координата)

**Почему неправильно**:
- Словарь навязывает структуру извне
- Не масштабируется
- Субъективность

**Решение**: Emergent Height (T-P5-056) ✅
- Высота возникает из семантических отношений
- Автокалибровка гравитационных центров
- Нет словаря

**Статус**: ✅ COMPLETED (Phase 5)

### 9. ❌ Статичное описание мира в памяти

**Проблема**: Описание комнаты сохраняется в память каждый шаг.

**Где**: `src/core/core.py` (process_experience)

**Почему неправильно**:
- Засоряет память дубликатами
- Статичный контент не меняется
- Нет новой информации

**Решение**: Сохранять только динамический контент
- Диалог (реплики воспитателя и Онтогена)
- Действия и их результаты
- НЕ сохранять описание окружения

**Статус**: ✅ FIXED (уже исправлено в коде)

### 10. ❌ Системный промпт в каждой генерации

**Проблема**: Системный промпт добавлялся в каждый запрос.

**Где**: `src/core/saiga_backend.py` (think)

**Почему неправильно**:
- Конфликт с форматом модели
- Попадает в ответы
- Засоряет контекст

**Решение**: Убрать системный промпт
- `_create_prompt()` формирует полный промпт
- Нет дублирования

**Статус**: ✅ FIXED (prompt_with_system = prompt)

---

## 📋 НЕЗАДОКУМЕНТИРОВАННЫЕ ЗАДАЧИ

### T-MEMORY-013 Memory-Based Dialogue Learning ⚠️ ВРЕМЕННЫЙ КОСТЫЛЬ
**Цель**: Обучение границам диалога через долгосрочную память  
**Подход**: Откорректированные примеры → память → in-context learning  
**Модуль**: src/core/saiga_backend.py, src/core/core.py  
**Тесты**: Интеграционные (проверка continuation_rate)  
**Приоритет**: P0 — CRITICAL (но это КОСТЫЛЬ)  
**Статус**: ✅ IMPLEMENTED (2025-12-02)

**⚠️ ВАЖНО**: Это **временное решение**, работающее со следствием, а не с причиной.

**Реализация** (временная):
- `_clean_response()` детектирует продолжения ← СИМПТОМАТИЧЕСКОЕ ЛЕЧЕНИЕ
- `_last_correction` хранит метаданные ← ОБРАБОТКА СЛЕДСТВИЯ
- `get_last_correction()` возвращает информацию ← КОСТЫЛЬ
- Интеграция в `core.py` (сохранение в память) ← ВРЕМЕННОЕ РЕШЕНИЕ

**Корневая причина**: Frozen model не может учиться

**Правильное решение**: Continuous Brain с gradient updates (T-CONTINUOUS-001)

**Статус миграции**: 🔴 ТРЕБУЕТ ЗАМЕНЫ НА CONTINUOUS BRAIN

**Метрики** (временные):
- continuation_rate (текущий: 1.0)
- Ожидается снижение до <0.2 через 100 примеров (но это не решает корневую проблему)

### T-CONTINUOUS-005 Coherence Metrics
**Цель**: Метрики связности текста для отслеживания прогресса  
**Подход**: Анализ структуры, повторений, осмысленности  
**Модуль**: src/core/coherence_metrics.py  
**Тесты**: 6 тестов  
**Приоритет**: MEDIUM  
**Оценка**: 1 день  
**Статус**: PENDING

### T-CONTINUOUS-006 Semantic Similarity Tracking
**Цель**: Отслеживание близости к эталонным ответам  
**Подход**: Cosine similarity с базой правильных ответов  
**Модуль**: src/core/semantic_similarity.py  
**Тесты**: 5 тестов  
**Приоритет**: MEDIUM  
**Оценка**: 1 день  
**Статус**: PENDING

### T-ARCHITECTURE-001 Volumetric Body Refactoring
**Цель**: Рассмотреть модель как "объёмное тело" с распределённой обработкой  
**Подход**: Усиление взаимосвязей между модулями  
**Модули**: Memory ↔ InternalWorld ↔ EmotionalBounds ↔ Brain  
**Тесты**: 15 тестов  
**Приоритет**: LOW (исследовательская задача)  
**Оценка**: 2 недели  
**Статус**: RESEARCH

**Концепция**: Код — не обёртка, а часть когнитивной архитектуры.

---

**Версия**: 4.0  
**Дата обновления**: 2025-12-02  


## Метрики успеха

### Iteration H (PHASE 1 — COMPLETED)
- ✅ T-NATURAL-001: Soft Emotional Bounds — DONE (интегрировано в core.py)
- ✅ T-NATURAL-002: Adaptive Novelty Threshold — DONE (интегрировано в memory.py)
- ✅ T-NATURAL-003: Memory Decay System — DONE (интегрировано в memory.py)
- **Статус**: 3/3 полностью завершено и интегрировано
- **Тесты**: 27 тестов (100% зелёные)
- 0 регрессий в существующих тестах
- **Следующий шаг**: Iteration I (Автономное сознание)

### Iteration I (✅ COMPLETED)
- **Неделя 1**: ✅ Needs System (15 тестов) + Adaptive Goals (12 тестов) — COMPLETED
- **Неделя 2**: ✅ Self-Model (17 тестов) + ✅ Metacognition (19 тестов) — COMPLETED
- **Неделя 3**: ✅ Autonomous Loop (21 тестов) + ✅ Action Planning (14 тестов) — COMPLETED
- **Неделя 4**: ✅ Creative Expression (19 тестов) + ✅ Detroit Test (7 тестов) + ✅ Integration (12 тестов) — COMPLETED
- **Итого**: 136/93 теста (146%), 9/9 модулей, все тесты зелёные, Detroit Test пройден

**Дата последнего обновления**: 2025-12-02  
**Версия**: 5.0  
**Критические изменения**: 
- Добавлена Iteration K (Continuous Brain)
- Обнаружено 10 искусственных ограничений
- Добавлено 3 незадокументированные задачи
- Философский анализ токенизации vs continuous representations
