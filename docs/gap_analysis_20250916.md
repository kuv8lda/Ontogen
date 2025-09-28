# Gap Analysis (2025-09-16)

Фокус: стабильность (S), устойчивость (R), безопасность (Sec), наблюдаемость (Obs), корректность поведения (Beh), скорость разработки (DX).

## 1. Сводная таблица статусов ключевых пунктов из `TODO.md`
| ID / Пункт | Кратко | Статус | Категория влияния | Причина / Наблюдения | Риск если отложить |
|-----------|--------|--------|-------------------|----------------------|--------------------|
| T-P1-001 TF-IDF fallback | TF-IDF индекс + novelty | Implemented (расширено) | S/R | Реализованы фоновые rebuild, watchdog, cooldown, ограничение признаков | Низкий |
| T-P1-002 Логирование novelty/sentiment/curiosity | Метрики в единый канал | Partially | Obs | Есть metrics.summary.state + metrics.aggregate; нет явного отдельного шага подсчёта curiosity влияний | Средний (прозрачность) |
| T-P1-003 Тесты novelty | Пустая/одна/несколько | Partially | S | Есть тесты `test_tfidf_workflow`, `test_tfidf_novelty`; не покрыты граничные случаи смешивания semantic/alpha | Средний |
| T-P1-004 Конфиг флаги & валидация | validate_config | Implemented | S/Sec | Модуль `config_validation` вызывается в раннере | Низкий |
| T-P1-005 Потокобезопасный rebuild | Lock + double-check | Implemented | R | Lock + фон воркер + watchdog | Низкий |
| T-P1-006 Док контракта novelty | Docstring/README | Not Implemented | DX/Obs | Нет отдельного документа | Низкий (но блокирует ясность) |
| Dual decay (T-P2-010) | Разделение быстрых/медленных | Partially | Beh | mood decay есть, отдельного dual-контура эмоций нет | Средний |
| Non-linear mapping (T-P2-011) | Sigmoid mapping | Not Implemented | Beh/Quality | placeholder только | Средний/Поведенческий дрейф |
| Trust/valence accumulation (T-P2-012) | Буфер насыщения | Not Implemented | Beh/Stability | Линейные шаги могут шуметь | Средний |
| SurprisePort (T-P2-013) | Порт интерфейс | Partially | Obs/Beh | Есть `BasicSurprisalService`, но нет формализованного порта | Низкий/Средний |
| Mock backend (T-P2-014) | Лёгкие прогоны | Not Implemented | DX/S | Тесты динамики дорогие | Средний (замедляет итерации) |
| Extended scenarios (T-P3-020) | JSON сценарии | Not Implemented | Obs/Beh | Нет папки сценариев | Низкий |
| Scatter & rolling corr (T-P3-021) | Новые визуализации | Partially | Obs | `analyze_dynamics` делает rolling corr, нет scatter | Низкий |
| Heatmap curiosity (T-P3-022) | Тепловая карта | Not Implemented | Obs | — | Низкий |
| Analyze enrichment (T-P3-023) | Top pos/neg sentiment | Not Implemented | Obs | Нет агрегации ответов в analyze | Низкий |
| SentimentPort (T-P3-024) | Адаптер | Not Implemented | S/Beh | Логика встроена в core | Средний (вязкость кода) |
| Sentence-transformers opt (T-P4-030) | Semantic path flag | Partially | Quality | Семантический индекс есть, но без отдельного флага включения/отключения модели явно через ONT_ENABLE_SEMANTIC_EMB | Низкий |
| Intrinsic reward skeleton (T-P4-031) | RLSignals | Partially | Beh/RL | Есть `IntrinsicRewardModule` базовый | Низкий |
| Intent classifier prototype (T-P4-032) | Расширенный | Implemented (basic) | Beh | Базовый rule-based расширен (threat words) | Низкий |
| Parameter sweep extensions (T-P4-033) | Dual decay / mapping | Not Implemented | DX/Research | sweep скрипт есть, но параметры не добавлены | Низкий |

## 2. Дополнительные обнаруженные пробелы
| Область | Gap | Предложение |
|---------|-----|------------|
| Sentiment observability | Нет счётчиков причин пропуска | Ввести счётчики: timeout, not_ready, infer_error (Task 3 & 14) |
| Trust/valence noise | Линейные скачки | Буфер сглаживания (Tasks 4–5, 20) |
| Generation mapping | Плоская логика | ONT_GEN_MAPPING_V2 + сигмоиды (Tasks 6, 21) |
| Surprisal порт | Нет формального контракта | Вынести в ports.py (Task 8, 22) |
| Input sanitization (caretaker) | Неполная нормализация верхнего уровня | Централизовать через InputSanitizer (Task 15) |
| Novelty blending docs | Отсутствие документа | Создать `novelty_path.md` (Task 2) |
| Visualization scalability | Скрипты монолитны | Выделить rolling utils (Task 19) |
| Backup atomicity | copytree без swap | Спецификация atomic swap (Task 25) |
| Thread guard tests | Нет теста деградации | Task 26 |

## 3. Риск Snapshot (сжатый)
- Поведение (trust/valence) может быть шумным → потенциально нестабильные кривые любознательности.
- Отсутствие порта Sentiment/Surprisal затруднит дальнейшую гексагонализацию.
- Отсутствие документа контракта novelty усложняет изменение эвристик и отладку.

## 4. Немедленные рекомендуемые действия (итерация текущая)
1. Документировать контракт novelty (Task 2).  
2. Добавить структурированные счётчики sentiment (Task 3 и 14).  
3. Специфицировать и реализовать буфер trust/valence (Tasks 4–5 + 20).  
4. Тесты границ alpha + TF-IDF background (Tasks 10–11).  
5. Sanitization caretaker input (Task 15).  
6. Подготовить интерфейсы портов (SentimentPort, SurprisalPort) — скелет (Tasks 7–8).  

## 5. Отложенные (следующая итерация)
- Non-linear gen mapping (Tasks 6, 21) после стабилизации trust/valence.
- Визуализации расширенные (Tasks 12, 13, 17–19). 
- Research / atomic backup (Task 25) — только после закрытия стабильности.

## 6. Критерии готовности текущей итерации
- Имеется документированный контракт novelty + doc в README ссылкой.
- Сентимент события и счётчики видны в structured log.
- Trust/valence сглажены или логика за флагом отключаема без побочных эффектов.
- Тесты: alpha clamp, TF-IDF background, input length, trust buffer (если включено).

## 7. Примечание по философии
Сохраняем fail-soft: любые новые адаптеры (SentimentPort, SurprisalPort) при сбое возвращают нейтральный сигнал (0.0 / None) и логируют warning, не ломая цикл. Все дополнительные вычисления — ленивые/за флагами, чтобы не подавлять потенциальное «ростки» поведения избыточной оптимизацией.

---
Сгенерировано автоматически 2025-09-16. Обновлять при закрытии блоков P1.
