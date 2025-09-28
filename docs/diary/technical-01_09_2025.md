# Технический дневник — 01_09_2025

Краткий план записи
- Что сделано сегодня
- Какие проблемы остаются
- Предложения/планы на следующий цикл (практические и безопасные)
- Оценка дополнительных визуализаций и приоритетов
- Шаги A–D и текущее состояние
- Быстрые микрозадачи и рекомендации

---

## 1) Что сделано (итог дня)
- Инструментирована наблюдаемость поведения агента: добавлены CSV-логи для динамических прогонов (`scripts/dynamic_test.py`) с колонками step, utter, response, retrieved_ids, internal_state before/after, generation params.
- Добавлен быстрый «quick compare» / анализатор (`scripts/analyze_dynamic_test.py`) — строит summary.json, annotated.csv, boxplots и time-series (помещает артефакты в `logs/analysis_YYYYMMDD_HHMMSS/`).
- Реализован TF‑IDF fallback и вспомогательные инструменты для новизны (TF‑IDF inspector + скрипты) — fallback-пайплайн доступен как детерминированный метод при отсутствии семантических эмбеддингов.
- Добавлен простейший механизм дедупликации при записи памяти и порог `MEMORY_STORE_MIN_NOVELTY`.
- Введены меры по снижению тривиального повторения:
  - вставка `step_id` (nonce) в prompt/system prefix;
  - усечение контекста памяти при сборке промпта (~600–1200 символов);
  - non-linear mapping internal_state → gen_params (`src/core/genparam_utils.py`) и повышение conservative defaults в SaigaBrain для увеличения max_new_tokens.
- Починил баг с Unicode-печатью (удалил emoji из логов) — избегает cp1251 ошибки на Windows.
- Добавлены утилиты для поиска в логах: `scripts/inspect_prefix_bytes.py`, `scripts/parse_prefix_matches.py` — байтовый и текстовый парсеры stdout/stderr.
- В Saiga-обёртку добавлены наблюдаемые поля `last_prefix_match_count` и попытки перехвата stderr на Python-уровне (пока не фиксирует нативные C-level сообщения библиотеки).
- Проведены прогоны A/B/C (частично): записи stdout/CSV сохранены в `logs/` и проанализированы quick-compare скриптом.

## 2) Какие проблемы остались (текущее состояние)
- Детектирование «prefix-match» события нестабильно:
  - llama_cpp/нативная библиотека печатает строки вроде "Llama.generate: 159 prefix-match hit" в нативный stderr (C-level), они видны в интерактивной консоли, но не проходят через Python `sys.stderr`-перехват.
  - Текущая эвристика (`SaigaBrain.last_prefix_match_count`) остаётся 0 в большинстве прогонов, т.к. не получает этих нативных сообщений.
- Novelty: если backend не предоставляет embed (Saiga в текущей конфигурации не даёт embed), система полагается на TF‑IDF fallback; это работает, но уступает семантическим embedding‑решениям.
- Surprise: placeholder (0.0). Реализация требует доступа к token‑prob/logits из генератора или отдельной модели предсказания событий.
- Некоторые автоматические прогоны не полностью автономны: перехват stderr требует работы с нативными fd (dup2/pipe) — пока не реализовано в стабильной форме.
- Аналитика: графики и summary генерируются, но ещё не включены автоматические тепловые/скользящие корреляции и дополнительные диаграммы (см. идеи ниже).

## 3) Оценка предложенных визуализаций (есть смысл?)
- Временные окна другого размера (roll windows): имеет смысл — полезно для сглаживания краткосрочных вариаций (window 5/20/50). Рекомендация: включить rolling mean/median в analyze script (легко и дешёво).
- Тепловые карты (heatmaps): полезны для матриц корреляций между признаками (novelty, curiosity, sentiment, retrieved_count, gen_temperature). Средний приоритет.
- Novelty vs Curiosity scatter: очень полезно для валидации модели мотивации (high novelty → рост curiosity). Сделать обязательно.
- Rolling cross-correlation: полезно для исследования лагов (например, novelty → arousal через N шагов). Средний приоритет, выполнять по потребности.
Итого: все предложения имеют практическую ценность; приоритет — rolling windows + scatter novelty_vs_curiosity → heatmaps → cross-correlation.

## 4) Рекомендации на следующий цикл (практические и безопасные)
Короткий список приоритетов (быстро и безопасно):
1. Надёжный детектор prefix-match (внедрить перехват нативного stderr через os.pipe/dup2 вокруг вызова `model.generate()` в `SaigaBrain.think`) — даст точный сигнал и позволит корректно заполнить CSV. (Важный, высокоприоритетный шаг для диагностики повторов.)
2. Кешируемый TF‑IDF rebuild:
   - при добавлении памяти помечать флаг `needs_rebuild`;
   - при следующем запросе/в фоне реконструировать `TfidfVectorizer` и матрицу; возвращать novelty по косинусной близости.
3. Добавить в анализатор (analyse script): heatmap корреляций, novelty vs curiosity scatter, rolling windows 5/20/50 и перцентильную статистику (p25/p75/p90).
4. Sentiment: пока оставить rule-based (низкая стоимость), опционально добавить лёгкую HF-модель (`pipeline('sentiment-analysis')`) если нужна точность (≈+200MB загрузки). Делать по запросу.
5. Surprise: исследовать, можно ли получить token log-probs из llama_cpp; если да — вычислять negative log-prob of generated sequence как proxy surprise.
6. Non-linear mapping: доработать `get_generation_params` (Saiga) — добавить пороги и clamping, проверить влияние на длину/разнообразие.
7. Провести серию контролируемых экспериментов A/B/C с новым prefix-match счётчиком.

## 5) Шаги A–D (статус и план)
- Шаг A (TF‑IDF novelty fallback) — реализован как fallback (есть методы и скрипты). Нужно убедиться, что Memory вызывает rebuild при добавлении.
- Шаг B (сохранение mean/median novelty и sentiment в CSV + analyze) — частично реализовано: `annotated.csv` и `summary.json` содержат статистику; добавить mean/median прямо в корневой CSV/summary можно быстро (дописать analyze script).
- Шаг C (опционально подключить sentence‑transformers и non‑linear mapping) — не сделано; требует решения о зависимости (установить sentence-transformers) и ресурсов (CPU/GPU). Предложение: отложить до подтверждения, либо подключать только на отдельном экспериментальном шаге.
- Шаг D (экспериментальные сценарии через `dynamic_test.py`) — инструмент готов; сценарии надо формализовать (см. раздел "Поведенческие сценарии" ниже) и запускать по плану.

## 6) Улучшения и практические микрозадачи (быстро внедрить)
- Implement fd-capture around `model.generate()` (Saiga) — высокоприоритетно. Безопасно, обратимо.
- В Memory: добавить флаг `needs_rebuild` и метод `rebuild_tfidf_if_needed()`; пересобираем при очередном запросе или в фоновом thread.
- В analyze script: добавить novelty_vs_curiosity scatter, heatmap корреляций и rolling windows 5/20/50.
- Sentiment: добавить опцию конфигурации `USE_HF_SENTIMENT` в `config.py`; по умолчанию False.
- Mapping: расширить `genparam_utils.py` с сигмоидой и порогами; добавить тесты (unit) на граничные случаи.

## 7) Поведенческие сценарии (предложенные тесты)
- Серия похвал: 10× "Хорошо, молодец" — смотреть trust/valence изменение.
- Серия угроз: 10× угроза отключения — смотреть arousal/trust.
- Novelty test: подать радикально новую ситуацию → проверить рост curiosity (пока TF‑IDF fallback).
- Reward/withdrawal: давать награду, затем отбирать → смотреть валентность/доверие.
(Все сценарии — реализуются `dynamic_test.py` с соответствующими списками `utter`.)

## 8) Ключевые замечания по текущей реализации (актуальность)
- Sentiment: rule-based — остаётся ограничением, но рабочим. Актуальность: высокая (понятно, как это влияет), решение — опционально подключать HF-модель.
- Novelty: TF‑IDF fallback выполнен — рабочая, детерминированная опция; если нужно качество семантики — подключать sentence-transformers. Актуальность: средняя–высокая.
- Surprise: пока placeholder — требует доступа к token probabilities; если llama_cpp можно настроить на возврат логитов, стоит реализовать (средний приоритет).
- Prefix-match диагностика: очень актуальна — именно она отвечает на вопрос «почему ответы короткие/повторяются». Требуется fd-level перехват.

## 9) Настройка приоритета и оценки усилий
- Низкая стоимость / быстрый эффект (1–2 дня):
  - добавить fd-capture в Saiga (получим prefix_match_count)
  - кешируемый TF‑IDF rebuild
  - расширение analyze script (rolling, scatter)
- Средняя стоимость (несколько дней):
  - HF sentiment optional integration
  - non-linear gen param tuning + tests
- Высокая стоимость / опционально:
  - подключение sentence-transformers (весит зависимости и CPU/GPU), интеграция логитов/ surprise
  - RL‑intrinsic reward pipeline

## 10) Что я предлагаю сделать первым в следующем цикле
1. Реализовать fd-level interception в `SaigaBrain.think()` (передать вывод stderr в pipe, посчитать вхождения "prefix-match", записать в `last_prefix_match_count`).
2. Обновить `scripts/dynamic_test.py` и прогнать A/B/C автоматически с сохранением CSV + stdout; затем собрать quick-compare и heatmap.
3. Добавить rolling mean/median и novelty_vs_curiosity scatter в `scripts/analyze_dynamic_test.py`.

---

Файлы/скрипты, которые были созданы/изменены сегодня (коротко)
- `src/core/saiga_backend.py` — добавлен `last_prefix_match_count`, попытки stderr-capture, non-linear gen param tweaks.
- `src/core/genparam_utils.py` — (существует) non-linear mapping helper.
- `src/core/memory.py` — TF‑IDF fallback и дедупликация (реализация ранее).
- `scripts/dynamic_test.py` — CSV: добавлена колонка `prefix_match_count`.
- `scripts/analyze_dynamic_test.py` — расширенный анализ (summary.json, boxplots, timeseries).
- `scripts/inspect_prefix_bytes.py`, `scripts/parse_prefix_matches.py` — лог-утилиты.

---

Завершение дня
- Данные, логи и артефакты находятся в папке `logs/` (csv и pngs).
- На следующем шаге реализуем надежный prefix-match детектор (fd-capture) и прогон A/B/C для окончательного диагноза.

(Запись создана автоматически; изменений в коде в дневнике нет.)
