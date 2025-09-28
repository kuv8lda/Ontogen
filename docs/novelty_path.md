# Novelty Path Contract

Дата: 2025-09-16
Статус: Draft (Iteration P1)

## Цели
Обеспечить детерминированную, устойчивую и расширяемую оценку "новизны" входного текста для:
- (a) фильтрации малозначимых / повторяющихся записей перед сохранением в память;
- (b) влияния на внутреннее состояние (curiosity / dopaminic proxies / intrinsic reward);
- (c) диагностического наблюдения (novelty vs trust/valence, корреляции).

## Источники новизны
Порядок деградации (fail-soft):
1. Semantic / Provider embeddings (SentenceTransformer или EmbeddingProvider порт) — при достаточном количестве документов и доступной модели.
2. TF-IDF индекс (лёгкий путь, всегда предпочтительно как fallback).
3. Если нет документов: возвращаем 1.0 (первое знание всегда максимально новое).
4. При любой внутренней ошибке конкретного пути — безопасное значение 0.0 и логирование warning.

## Интерфейсы
Основной публичный метод: `Memory.get_novelty(query_text: str, prefer: str='auto', n_results: int=3) -> float`.

Аргументы:
- `prefer`: 'auto' (по умолчанию), 'semantic', 'tfidf'.
- `n_results`: количество ближайших соседей для усреднения дистанций.

Возврат: float в диапазоне [0.0, 1.0]. Значения ближе к 1.0 — более высокая новизна.

## Формулы
- TF-IDF: `novelty = mean( clamp(1 - cosine_similarity(q, d_i), 0, 1) for i in TopN )` где TopN — n ближайших по косинусной близости (минимальные расстояния).
- Semantic / Provider: аналогично TF-IDF, но в пространстве sentence embeddings или расстояний бэкенда.
- Blending (auto): если обе оценки доступны и `0 < alpha < 1`:
  `blended = alpha * semantic + (1 - alpha) * tfidf`, где `alpha = SEMANTIC_NOVELTY_ALPHA`.

## Конфигурационные флаги
| Флаг | Назначение | Тип | Default |
|------|------------|-----|---------|
| `ONT_MEMORY_TFIDF_ENABLED` | Включение TF-IDF пути | bool | 1 |
| `ONT_MEMORY_TFIDF_BACKGROUND_REBUILD` | Фоновая перестройка индекса | bool | 0 |
| `ONT_MEMORY_TFIDF_EAGER_BUILD` | Ранняя перестройка при старте | bool | 0 |
| `ONT_MEMORY_TFIDF_MIN_DOCS` | Мин. docs для TF-IDF индекса | int | 1 |
| `ONT_MEMORY_TFIDF_REBUILD_COOLDOWN_SEC` | Кулдаун между перестройками TF-IDF (сек) | float | 0.75 |
| `ONT_MEMORY_TFIDF_MAX_FEATURES` | Ограничение признаков | int | 0 (→4096) |
| `ONT_MEMORY_TFIDF_MAX_DOCS` | Ограничение числа документов | int | 0 |
| `ONT_SEMANTIC_NOVELTY_ALPHA` | Коэффициент смешивания | float | 0.6 |
| `ONT_SEMANTIC_NOVELTY_MIN_DOCS` | Мин. docs для semantic пути | int | 25 |
| `ONT_MEMORY_STORE_MIN_NOVELTY` | Порог сохранения новой памяти | float | 0.02 |
| `ONT_NOVELTY_CURIOSITY_GAIN` | Коэффициент влияния novelty на рост curiosity | float | 0.1 |

## Устойчивость
- Все rebuild обёрнуты в try/except, ошибки не рушат цикл.
- TF-IDF rebuild имеет cooldown и lock для предотвращения thrash.
- Semantic индекс имеет таймаут (`MEMORY_SEMANTIC_BUILD_TIMEOUT`) и автоотключение после N неудач.
- Watchdog перезапрашивает TF-IDF rebuild при подвисании фонового воркера.

## Наблюдаемость
События (structured logging):
- `tfidf.rebuild.start` / `tfidf.rebuild.success` / `tfidf.rebuild.fail`
- `semantic.rebuild.success` / `semantic.rebuild.fail` / `semantic.rebuild.flagged`
- `novelty.latency.{tfidf|semantic|blend}` каждые N вызовов (`MEMORY_NOVELTY_LATENCY_LOG_EVERY`).

Рекомендуемая агрегация: среднее и медиана novelty по окну (реализовано в metrics.aggregate).

## Принципы fail-soft
1. Любая внутренняя ошибка пути → возвращаем 0.0 и логируем (debug/warning).
2. Отсутствие документов → 1.0 (стимулировать формирование первичного знания).
3. Выход значений за диапазон → clamp [0, 1].

## Производительность
- TF-IDF матрица хранится в sparse CSR — ограничение признаков снижает память.
- Semantic encode выполняется пакетами (`MEMORY_SEMANTIC_REBUILD_MAX_BATCH`).
- Минимизация rebuild частоты через счетчик новых документов и rolling mean новизны.

## Причины выбора подхода
- TF-IDF обеспечивает стабильность и детерминизм без тяжёлых моделей.
- Semantic (опционально) повышает чувствительность к перефразировкам.
- Мягкое смешивание(alpha) сглаживает скачки при частичных rebuild.

## Точки расширения (дальше)
- Выделение MemoryAdapter (порт) для TF-IDF / semantic стратегий.
- Подключение альтернативных векторов (BM25, SPLADE) за флагами.
- Хранение precomputed новизны при добавлении документа (для ретроспективного анализа первого появления паттерна).

## Применение к внутреннему состоянию
Сейчас novelty влияет на рост curiosity как: `curiosity += novelty * NOVELTY_CURIOSITY_GAIN` (с клэмпом итогового значения в [0,1]).
Ранее коэффициент был жёстко зашит (0.1); теперь параметризован через переменную окружения.

## Acceptance Criteria (готовность пути)
- Возврат значения в [0,1] во всех тестируемых сценариях.
- При alpha=0 → идентичен TF-IDF пути; при alpha=1 и доступной semantic модели → semantic оценка.
- При недоступности sklearn → semantic или 0.0 (если semantic тоже недоступен).
- Латентность TF-IDF оценки < 5ms (целевой ориентир для средней длины входа ~200 токенов на CPU среднего уровня; не жёстко, мониторинг через latency лог).

---
Поддерживать документ в актуальном состоянии при изменении логики blending или добавлении новых флагов.
