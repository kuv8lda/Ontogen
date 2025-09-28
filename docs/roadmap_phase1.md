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
