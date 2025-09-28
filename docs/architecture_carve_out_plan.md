# Архитектурный Carve-Out План (Hexagonal Migration Phase 2–5)

Документ фиксирует последовательность безопасной декомпозиции монолита и уплотнение дублирующей логики без потери поведения. Принцип: один маленький инкремент = наблюдаемое улучшение + регрессия минимальна. После каждого шага: (1) линт/импорт проверка, (2) быстрая ручная генерация 2–3 циклов в интерактивном режиме.

## Оси декомпозиции
1. **Генерация**: разделить построение промпта, вызов backend, очистку ответа, вычисление surprisal.
2. **Цикл (orchestration)**: отделить пользовательский I/O от бизнес-состояния и метрик.
3. **Память**: отделить инфраструктуру (Chroma / файловые бэкапы) от эвристик новизны.
4. **Наблюдаемость**: унифицировать события (metric, dynamics, lifecycle) через LoggingPort.
5. **Аналитика / эвристики**: surprisal, novelty blend, intent классификация — изолировать в сервисы с маленьким контрактом.

## Новые / уточняемые Порты
| Порт | Цель | Вход | Выход | Ошибки |
|------|------|------|-------|--------|
| PromptBuilderPort | Конструирование prompt из текущего состояния | state snapshot, user_input, config | prompt str | ValueError (пустой ввод) |
| ResponseCleanerPort | Нормализация/фильтрация вывода модели | raw text | cleaned text + flags | None (idempotent) |
| SurprisalPort | Унификация расчёта неожиданности | tokens/logprobs или (prompt, response) | surprisal float, source, reason | Graceful fallback -> None |
| EmbeddingProvider (уточнить) | Извлечение эмбеддингов | text batch | list[vector] | ProviderUnavailable |
| HealthcheckPort | Диагностика готовности | None | status dict | None |

## Fаза 2: Observability Finish + Prints
Цель: Завершить Task 79/80.
Шаги:
1. Инвентаризация всех `print` (кроме пользовательского ввода/вывода). 
2. Замена на `log.debug/info` с согласованными event_name (`backend.init`, `memory.rebuild.start`, ...).
3. CSV метрики → `logger.log_metric_row` (миграция: параллельная запись некоторое время, после сверки – удаление CSV кода).
4. Добавить `step_id` корреляцию во все метрик-события.

Acceptance: Нет "внутренних" print в `saiga_backend`, `core`, `brain`, `memory`; metrics.csv не создаётся при типовом запуске.

## Фаза 3: Генерационный конвейер (Prompt/Response/Surprisal)
Шаги:
1. Вынести текущую логику построения prompt из `core`/`brain` в `prompt_builder.py` и оформить как адаптер PromptBuilderPort.
2. Вынести очистку (обрезка повторов, trimming) в ResponseCleanerPort. `brain` вызывает порт, сравниваем результат со старым (A/B: логировать расхождения hash(raw) vs hash(cleaned)).
3. Ввести SurprisalPort: текущая реализация surprisal извлекается из backend; перенести расчёт в отдельный сервис, backend лишь возвращает логпробы (если умеет). Для GPT2 — заглушка.
4. Обновить BrainBackend контракт: опционально возвращать token-level meta; если нет — SurprisalPort graceful fallback.

Acceptance: Код в `brain.py`/`saiga_backend.py` не содержит строковых манипуляций prompt/cleaning; surprisal хранится только в сервисе.

## Фаза 4: Orchestrator Decomposition
Шаги:
1. Создать `dynamics_service.py` (pure functions): compute_next_state(previous_state, perception, intent, novelty, surprise).
2. Создать `cycle_orchestrator.py` – координирует: (a) сбор perception, (b) вызов PromptBuilderPort, BrainBackend, ResponseCleanerPort, SurprisalPort, MemoryPort, (c) логирование dynamics.
3. `core.py` редуцируется до тонкого фасада (инициализация адаптеров + запуск цикла / CLI interaction).

Acceptance: В `core.py` нет бизнес-логики обновления состояния; тест на один цикл может мокать все порты.

## Фаза 5: Memory Refine & Maintenance Consolidation
Шаги:
1. Определить MemoryAdapter (инфраструктура) vs MemoryService (эвристики новизны, blend, rebuild triggers).
2. Консолидировать maintenance скрипты: единый `memory_admin.py` (команды: stats, rebuild, export, backup_now, validate_embeddings).
3. Ввести кэш эмбеддингов (LRU) перед MemoryAdapter.
4. Механизм dedup (hash window + optional semantic near-duplicate check внутри последнего окна N).

Acceptance: `memory.py` не содержит прямых файловых операций/Chroma вызовов – только через MemoryAdapter.

## Фаза 6: Diagnostics / Health / Redaction
Шаги:
1. HealthcheckPort + простая агрегация статуса (backend ready, memory size, last rebuild lag).
2. Redaction слой: адаптер-обёртка над LoggingPort (конфиг шаблонов: email, возможные секреты, длинные base64 > threshold).
3. Объединение диагностических скриптов; каталог `scripts/diagnostics` → README с матрицей функций.

Acceptance: Любой лог проходит через redaction; endpoint / CLI health команда выдаёт статус код 0 только при готовности.

## Фаза 7 (Опциональная): Intent & Intrinsic Reward Evolution
Шаги:
1. Вынести intent классификацию в отдельный `intent_service.py`.
2. Добавить конфигурируемую таблицу правил + ML fallback (отключаемый env-флаг).
3. Интегрировать сигнал в dynamics_service.

Acceptance: В orchestrator intent извлекается через один порт, покрыт тестами edge-case (неизвестная команда, пустой ввод).

## Сквозные Нефункциональные Требования
- Любой новый модуль < 500 LOC; если выше — дробление.
- Каждый шаг оставляет систему runnable; без big bang.
- Логирование: каждое событие имеет поля: timestamp (адаптер), level, event, step_id?, cycle_id?, payload.
- Ошибки: не сужать существующие широкие except; добавлять structured warning.

## Риски и Митигирование
| Риск | Митигирование |
|------|---------------|
| Потеря поведения при переносе prompt logic | A/B лог: hash(old_prompt), hash(new_prompt) первые 100 циклов |
| Утечка производительности (доп адаптеры) | Ленивая инициализация, кеширование adapters singleton через bootstrap |
| Лограздувание | Ввести `ONT_LOG_LEVEL` и sampling некоторых debug событий |
| Сложность rollback | Каждый шаг атомарен, чёткий diff, отдельный commit |

## Приоритизация (кратко)
1. Завершить Observability (Фаза 2) – снижает шум и облегчает дальнейший рефактор.
2. Генерационный конвейер (Фаза 3) – уменьшает связность.
3. Orchestrator decomposition (Фаза 4).
4. Memory разделение (Фаза 5).
5. Diagnostics & redaction (Фаза 6).
6. Intent эволюция (Фаза 7).

## Метрики Успеха
- Средний размер изменённых файлов (< 700 LOC) — снижение для `saiga_backend` >= 25% к Phase 4.
- Покрытие логами цикла: >= 1 dynamics событие / цикл.
- Время холодного старта без модели не увеличено > +5%.
- Кол-во внутренних print: 0.

---
Обновлять документ по мере завершения фаз (раздел CHANGELOG секцией внизу при первой правке после Phase 2).
