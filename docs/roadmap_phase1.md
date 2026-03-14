# Roadmap Phase 1 (Hexagonal Migration & Stability)

Цель фазы: закрепить устойчивость, наблюдаемость и управляемость поведения агента, подготовив почву для дальнейшего выноса портов и упрощения монолитных компонентов.

## Структура фаз
- P0 (Stability / Safety): ресурсные guard'ы, watchdog, отключаемый legacy CSV, тесты устойчивости.
- P1 (Observability Refactor): полный переход на LoggingPort, отказ от dual-write, унификация формата событий.
- P2 (Behavior Evolution): расширенный intent классификатор, улучшенные нелинейные маппинги internal_state→генерация, расширенные intrinsic signals.

## P0 — Критерии завершения
- [x] TF-IDF watchdog + cooldown тесты
- [x] Skip reason счётчики и тест
- [x] Semantic failure auto-disable + тест
- [x] Novelty blend тест
- [x] Sentiment timeout fallback тест
- [x] CSV dual-write флаг (выключение legacy по флагу)
- [x] LoggingPort smoke тест
- [x] Resource guard semantic (psutil)
- [x] Graceful shutdown test

## P1 — План
1. Полное удаление legacy CSV записи (включение `ONT_DISABLE_LEGACY_CSV_METRICS=1` по умолчанию после периода стабильности).
2. Расширение событий: `behavior.change`, `memory.store`, `memory.skip` с унифицированными полями (`ts`, `event`, `kind`).
3. IntentClassifierPort (вынос из core) + unit тесты.
4. ResponseCleaner / PromptBuilder порты (частичная изоляция логики генерации).
5. Документация формата событий (`docs/metrics_events.md` обновить) + схема JSON.
6. Добавление heatmap / multi-window визуализаций на основе событий без CSV.

## P2 — План
1. Расширенный mapping internal_state → генерационные параметры (экспоненциальные/кусочные функции).
2. Intrinsic reward trace с адаптивным decay.
3. Контекстно адаптивная любознательность (coverage-aware scaling).
4. Прогнозирование эмоций других агентов (подготовка интерфейса).
5. Intent ML-модель (тонкая настройка позже) в отдельном адаптере.
6. **✅ COMPLETED**: Исправление llama-cpp-python logprobs (T-MEMORY-002)
   - ✅ Добавлен `logprobs=True` в gen_kwargs (saiga_backend.py)
   - ✅ Fallback на eval_logits сохранён для надёжности
   - ✅ Протестировано получение token_logprobs
   - ✅ Результат: surprise_source="llama_cpp", token_count > 0

7. **🚨 NEW CRITICAL**: Emotional Dynamics Fix (T-DYNAMICS-001)
   - Разделить логику Trust/Valence (разные коэффициенты для sentiment/intent)
   - Trust = долгосрочные отношения (медленный decay к 0.5)
   - Valence = текущее настроение (быстрый decay к 0.5)
   - Curiosity = естественный decay (0.99) + противодействующие силы
   - Добавить естественные колебания (шум)
   - Цель: корреляция Trust-Valence < 0.7, Curiosity не застревает на 1.0

8. **✅ COMPLETED**: UTF-8 Encoding Fix (T-ENCODING-001)
   - ✅ Установка UTF-8 локали перед загрузкой модели
   - ✅ Исправлены битые символы (кракозябры)
   - ✅ Модель теперь генерирует корректный русский текст
   - Отчёт: docs/SESSION_2025_12_02_OBSERVATIONS.md

9. **🔄 NEW**: Play Mode Detector (T-PLAY-001)
   - Различение творческой игры от галлюцинаций
   - Анализ игровых маркеров + эмоциональное состояние
   - Проверка противоречий с World state
   - Приоритет: HIGH

10. **🔄 RESEARCH**: Volumetric Body Architecture (T-ARCH-001)
    - Распределённая обработка вместо централизованной
    - Усиление взаимосвязей Memory ↔ InternalWorld ↔ EmotionalBounds ↔ Brain
    - Код как часть когнитивной архитектуры
    - Приоритет: MEDIUM

## Новые флаги (введены в P0)
| Флаг | Назначение |
|------|------------|
| `ONT_DISABLE_LEGACY_CSV_METRICS` | Выключение записи CSV метрик/динамики |
| `SEMANTIC_GUARD_ENABLE` | Включение RAM guard перед загрузкой sentence-transformers |
| `SEMANTIC_GUARD_MIN_FREE_BYTES` | Минимум свободной RAM в байтах для semantic |
| `SEMANTIC_GUARD_MIN_FREE_FRACTION` | Минимальная доля свободной RAM для semantic |

## Риски и смягчение
| Риск | Смягчение |
|------|-----------|
| Скрытые зависимости на CSV | Поиск grep + временный dual-write флаг для отката |
| OOM при semantic | Resource guard + batch лимиты + auto-disable на fail |
| Деградация метрик после отключения CSV | Добавить тест событийных логов (smoke) и визуализации на JSONL |
| Зависание потоков rebuild | Watchdog + close() ожидание краткого окна |
| **✅ Отсутствие logprobs от llama-cpp** | **Добавлен logprobs=True в gen_kwargs (FIXED 2025-12-02)** |
| **✅ Битые символы (encoding)** | **Установка UTF-8 локали (FIXED 2025-12-02)** |
| **🚨 Trust ≈ Valence корреляция ~1.0** | **Разделить логику Trust/Valence, добавить естественный decay** |
| **🚨 Curiosity застревает на 1.0** | **Добавить естественный decay + противодействующие силы** |
| **🔄 Игра vs Галлюцинации** | **Детектор игрового режима (T-PLAY-001)** |

## Метрики успеха
- 0 аварийных исключений в цикле за 10k шагов стубового бэкенда.
- Полная воспроизводимость графиков без CSV.
- Среднее время шага не увеличилось (>5%) после включения портов.

## Следующие шаги (оперативно)
- [ ] IntentClassifierPort вынос
- [ ] Расширение событий memory (store/skip)
- [ ] Док обновление metrics_events схемы
- [ ] Heatmap генерация из событий

---
Эта дорожная карта будет дополнительно уточняться по мере стабилизации P1.
