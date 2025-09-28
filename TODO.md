# Ontogen TODO (2025-09-09)

Фокус: в порядке приоритета — 1) стабильность, 2) устойчивость (resilience), 3) безопасность, 4) наблюдаемость, 5) корректность моделей состояний, 6) удобство/скорость разработки, 7) визуализации/аналитика.

Статусы: PENDING / IN_PROGRESS / BLOCKED / DONE / DEFERRED.

## Legend приоритетов
- P1 — критично (основная логика может давать некорректные состояния или данные трудно диагностировать)
- P2 — важно (улучшает точность / снижает риск деградации)
- P3 — полезно (ускоряет разработку / расширяет анализ)
- P4 — исследование / nice-to-have

## Ближайший рабочий конвейер (итеративные шаги)
1. (P1) Ввести TF-IDF fallback для novelty (без внешних тяжёлых моделей) — безопасно и быстро.
2. (P1) Логирование novelty / sentiment / curiosity в унифицированный канал (LoggingPort или временно CSV если ещё не мигрировано) + агрегация.
3. (P1) Добавить тесты на корректность расчёта novelty (пустая память, один элемент, несколько, обновление после добавления).
4. (P1) Ввести флаг конфигурации ONT_MEMORY_TFIDF_EAGER_BUILD / ONT_MEMORY_TFIDF_ASYNC_REBUILD.
5. (P1) Добавить потокобезопасный rebuild (lock) и ленивую пересборку по флагу needs_rebuild.
6. (P1) Документировать контракт Memory.get_novelty_score (README / docstring).
7. (P1) Рефактор обновления internal_state: отделить быстрые эвристики (sentiment) от «медленных» (mood decay) — подготовка к внедрению двух временных констант.
8. (P2) Ввести dual decay (fast_emotion_half_life, mood_half_life) и тесты на экспоненциальное затухание.
9. (P2) Добавить non-linear mapping internal_state → gen_params (clamp + piecewise / sigmoid) под флагом ONT_GEN_MAPPING_V2.
10. (P2) Структурировать trust/valence обновления: накапливаем score с saturation (+/- caps), добавить частотный буфер последних N взаимодействий.
11. (P2) Подготовить интерфейс SurpriseProvider (порт) + заглушка; логирование surprise=0 пока backend не даёт вероятности.
12. (P2) Mock backend для массовых прогонов (детерминированный, без загрузки модели) + тесты динамики.
13. (P2) Интегрировать sanity-check проверки конфигурации при старте (валидация диапазонов параметров, предупреждения).
14. (P3) Расширить dynamic_test сценарии: Novelty spike, Reward withdrawal, Praise vs Threat series.
15. (P3) Визуализации: scatter novelty vs curiosity, rolling cross-correlation (пакет скриптов в scripts/visualize_extended/).
16. (P3) Heatmap curiosity (ось: шаг, окно времени) → PNG + сохранение в logs/plots/.
17. (P3) Расширить analyze_dynamics: средние/медианы novelty/sentiment, топ-5 позитивных/негативных ответов.
18. (P3) Инкапсулировать sentiment в адаптер (SentimentPort) — возможность подмены rule-based / HF pipeline.
19. (P3) Док генерации: описание маршрута восприятие→state→gen_params→ответ.
20. (P4) Исследовать sentence-transformers embeddings (под флагом ONT_ENABLE_SEMANTIC_EMB) + graceful degradation.
21. (P4) Intrinsic reward каркас (curiosity как reward) — прототип отдельного модуля RLSignals.
22. (P4) Intent classifier (rule-based → возможный модельный) для усиления разных путей обновления эмоциональных обозначений.
23. (P4) Эксперимент: параметрический sweep dual decay & mapping V2.

## Детализированные задачи

### P1 Стабильность / Устойчивость / Безопасность
T-P1-001  TF-IDF novelty fallback
  Steps:
  - Определить класс/подсистему Memory для хранения vectorizer/state.
  - Собрать все тексты (корпус) → TfidfVectorizer (min_df=1, sublinear_tf=True ?, ngram_range=(1,2) под флагом) 
  - Кешировать матрицу X (sparse CSR).
  - Метод compute_novelty(text): трансформ → вектор v → косинусная близость к X → novelty = 1 - max(similarity) (если память пуста ⇒ 1.0 baseline).
  - Добавить порог min_corpus_size_before_novelty (иначе возвращать 1.0 или 0.5 — решить и документировать).
  - Флаги: ONT_MEMORY_TFIDF_ENABLED=1 (default), ONT_MEMORY_TFIDF_ASYNC_REBUILD=1.
  - Ленивая пересборка: при добавлении памяти set needs_rebuild; при первом запросе после добавления — rebuild.
  - Логи: время сборки, размер корпуса, dim.
  - Тесты: пустая память, один элемент, повторяющаяся запись, совершенно новая запись.

T-P1-002  Логирование novelty/sentiment/curiosity
  Steps:
  - Добавить вызов logger.log_metric_row({'step':…, 'novelty':…, 'sentiment':…, 'curiosity':…}).
  - Обновить analyze_dynamics для чтения этих колонок.

T-P1-003  Тесты novelty
  Steps:
  - Фикстура MemoryMock с искусственными записями.
  - Тест: identical text → низкая novelty (< eps).
  - Тест: orthogonal текста (разные слова) → высокая novelty (>0.8).
  - Property-like random shuffle слов не меняет novelty заметно.

T-P1-004  Конфиг флаги & валидация
  Steps:
  - Функция validate_config: проверяет диапазоны (0<=alpha<=1 и т.п.).
  - Лог предупреждений вместо исключения (fail-soft философия).

T-P1-005  Потокобезопасная пересборка TF-IDF
  Steps:
  - Lock (threading.RLock) вокруг rebuild.
  - Double-checked pattern: если другой поток уже пересобрал — пропустить.

T-P1-006  Документировать контракт Memory.get_novelty_score
  Steps:
  - Docstring с формулой.
  - Обновить README (раздел Novelty Path).

### P2 Расширение модели внутреннего состояния
T-P2-010  Dual decay (emotion vs mood)
  Steps:
  - Поля state.mood_{valence,arousal}? или отдельная структура.
  - Параметры half_life быстрой и медленной компоненты.
  - update(): emotion_decay(), mood_drift(emotion influence).

T-P2-011  Non-linear mapping internal_state → gen_params
  Steps:
  - Функция map_state(state) возвращает {temperature, top_p, repetition_penalty}.
  - Sigmoid/softplus для temperature на основании curiosity.
  - Clamp границ (температура [0.2, 1.4]).
  - Флаг включения.

T-P2-012  Trust/valence saturated accumulation
  Steps:
  - Накопительный буфер последних N взаимодействий (deque).
  - Сумма с коэффициентами; saturating arithmetic.

T-P2-013  SurprisePort каркас
  Steps:
  - Интерфейс get_last_surprise() / compute(pred_logits, chosen_tokens).
  - Внедрить заглушку в backend (возвращает None/0). Логирование.

T-P2-014  Mock backend
  Steps:
  - Класс с детерминированной генерацией (например, echo + шаблон). 
  - Параметры: latency_ms, noise_level.
  - Скрипт тестового цикла без загрузки модели.

### P3 Наблюдаемость / Аналитика / Dev Speed
T-P3-020  Extended dynamic scenarios
  Steps:
  - Папка scripts/dynamics_scenarios/ + шаблон run_scenario.py.
  - Сценарии: novelty_spike.json, reward_withdrawal.json, praise_threat.json.

T-P3-021  Scatter & rolling correlation viz
  Steps:
  - Скрипт: scripts/visualize_extended/scatter_novelty_curiosity.py.
  - Rolling window correlation (pandas rolling) → CSV + PNG.

T-P3-022  Heatmap curiosity
  Steps:
  - pivot(step vs window_index) → seaborn heatmap.

T-P3-023  Analyze dynamics enrichment
  Steps:
  - Вычислить mean/median, top-5 pos/neg sentiment responses.
  - Экспорт JSON summary.

T-P3-024  SentimentPort
  Steps:
  - Интерфейс + реализация RuleBasedSentimentAdapter (существующий код перенести).
  - Позже HF adapter.

T-P3-025  Док архитектурного пути восприятия
  Steps:
  - Диаграмма (mermaid) + текст.

### P4 Исследования
T-P4-030  Sentence-transformers integration (optional)
  Steps:
  - Ленивая загрузка модели.
  - Флаг ONT_ENABLE_SEMANTIC_EMB.
  - Fallback order: semantic → TF-IDF.

T-P4-031  Intrinsic reward skeleton
  Steps:
  - Модуль rl_signals.py с compute_intrinsic(curiosity, surprise).
  - Логирование reward_int.

T-P4-032  Intent classifier prototype
  Steps:
  - Rule sets (praise, threat, request, personal, meta).
  - Логирование intent.

T-P4-033  Parameter sweep dual decay / mapping
  Steps:
  - Расширить scripts/tuning/parameter_sweep.py новыми параметрами.

## Риски и меры
- TF-IDF rebuild может быть дорогим при частых вставках: смягчаем ленивой пересборкой и batch threshold.
- Потенциальная гонка при одновременных вычислениях novelty — решаем lock + double-check.
- Утечки памяти при хранении матрицы: периодическая чистка при >N записей (деф. порог TBD).
- Непредсказуемое влияние новой mapping функции — за флагом + тестовые прогоны.

## Следующие шаги (исполнение)
Iteration 1 Target Output: работающий TF-IDF novelty + логирование метрик + базовые тесты.
Iteration 2: dual decay + mapping v2 (за флагами) + mock backend.
Iteration 3: расширенные визуализации и сценарии.
Iteration 4: исследовательские фичи (semantic embeddings, intrinsic reward).

---
Автоматически сгенерировано помощником 2025-09-09. Задачи можно редактировать вручную. Не удаляйте идентификаторы.
