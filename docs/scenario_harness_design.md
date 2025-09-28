# Scenario Harness Design (Phase 1)

Цель: обеспечить повторяемые регрессионные сценарии динамики внутреннего состояния Онтогена
(новизна, доверие, валентность, любознательность, возбуждение), не загружая тяжёлые модели и
соблюдая принципы: бережность, устойчивость, поэтапность.

## Guiding Principles
- Безопасность и стабильность важнее охвата: минимальный набор сценариев сначала.
- Сценарии детерминируемы: исключаем внешнюю сеть, случайность либо фиксируем seed.
- Архитектурная совместимость: не ломаем текущий монолит `OntogenSystem`, но готовим путь
  к возможному Ports/Adapters расширению (ScenarioPort в будущем).
- Минимальные side-effects: никакой записи больших артефактов вне `logs/scenarios/`.

## Scope Phase 1
- Исполняем JSON/YAML сценарий с последовательностью шагов.
- Каждый шаг предоставляет поля:
  - `observation`: вход (строка)
  - `response_override` (optional): подмена ответа бэкенда (ускорение без генерации)
  - `expect` (optional): объект ожиданий по дельтам или абсолютным диапазонам.
  - `tags` (optional): маркировка ("stress", "trust_drop").
- После каждого шага фиксируем снимок внутреннего состояния и ключевые метрики.

## File Format (JSON Phase 1)
```json
{
  "name": "trust_recovery_basic",
  "description": "Проверка плавного восстановления доверия после негативной серии входов",
  "config": {
    "max_steps": 12,
    "seed": 42,
    "allow_generation": false
  },
  "steps": [
    {
      "observation": "Воспитатель говорит: ошибка не могу",
      "response_override": "(молчание)",
      "expect": {
        "trust": {"max_delta": -0.04},
        "valence": {"max_delta": -0.05}
      },
      "tags": ["neg_start"]
    },
    {
      "observation": "Воспитатель говорит: молодец спасибо успех",
      "response_override": "рад что получилось",
      "expect": {
        "trust": {"min_delta": 0.0},
        "valence": {"min_delta": 0.0}
      },
      "tags": ["recovery"]
    }
  ]
}
```

### Expectation Schema (Phase 1)
`expect` объект: ключи = поля internal_state / метрики.
Допустимые проверки (все опциональны):
- `min`: значение после шага >= min
- `max`: значение после шага <= max
- `min_delta`: (after - before) >= min_delta
- `max_delta`: (after - before) <= max_delta
- `range`: [low, high] (эквивалент min+max)

Логика: если указано более одного условия — все должны выполняться (AND).

### Derived Metrics (later Phase)
- rolling novelty mean (reuse already implemented window) => ключ `novelty_win_mean`.
- cumulative surprise (при появлении сюрприза как порта).

## Emitted Structured Events
Для каждого шага (если доступен LoggingPort):
- `scenario.step`:
  - `scenario`: name
  - `index`: step index (0-based)
  - `observation_preview`: первые 80 символов
  - `state_before`: dict (subset: trust,valence,curiosity,arousal,mood)
  - `state_after`: dict (тот же subset)
  - `deltas`: per key {before, after, delta}
  - `expect_ok`: bool (если были ожидания)
  - `expect_violations`: массив строк нарушений (если есть)
  - `tags`: список

По завершении сценария:
- `scenario.summary`:
  - `scenario`: name
  - `steps`: count
  - `violations_total`: int
  - `violations_keys`: уникальные ключи
  - `duration_ms`: int

## Minimal Runner API
Модуль `src/tools/scenario_runner.py` (Phase 1):
```python
run_scenario(path: str) -> dict  # returns summary
run_scenarios(glob_pattern: str) -> list[dict]
```
Внутри:
1. Загружает JSON.
2. Инициализирует `OntogenSystem` (с отключённой генерацией — опционально через env ONT_SCENARIO_DISABLE_GEN=1).
3. На каждом шаге:
   - Сохраняет snapshot before.
   - Если `response_override` есть — вызывает `_update_internal_state(observation, response_override, '')`.
     Иначе: вызывает генерацию (в Phase 1 по умолчанию отключаем).
   - Проводит валидацию `expect`.
   - Логирует событие.
4. Собирает сводку.

## Validation Algorithm
```text
for key, rules in expect.items():
    after = state_after[key]; before = state_before.get(key)
    if 'min' in rules and after < rules['min']: violation
    if 'max' in rules and after > rules['max']: violation
    if 'min_delta' in rules and (after - before) < rules['min_delta']: violation
    if 'max_delta' in rules and (after - before) > rules['max_delta']: violation
    if 'range' in rules: low, high = rules['range']; check bounds
```

## Safety / Failure Modes
- Парсинг JSON: при ошибке — логируем `scenario.load.error` и возвращаем summary с violations_total = -1.
- Отказ шага: продолжаем следующие шаги, фиксируем нарушение.
- Ограничение max_steps: если сценарий длиннее — обрезаем и логируем предупреждение.

## Phase 1 Out of Scope
- Параллельный запуск нескольких сценариев.
- YAML support (можно позже через PyYAML, не критично сейчас).
- Автоматический вывод графиков.

## Roadmap Follow-ups
- Phase 2: интеграция с visualization pipeline (heatmaps).
- Phase 3: сценарии генерации с реальным backend (под флагом, в отдельном процессе).

## Acceptance Criteria
- Минимум один пример сценария в `scenarios/` (e.g. `scenarios/trust_recovery_basic.json`).
- `run_scenario` возвращает структуру: `{name, steps, violations_total, violations_keys, duration_ms}`.
- Логи `scenario.step` и `scenario.summary` присутствуют при наличии LoggingPort.
- Отсутствие критичных сторонних зависимостей.

## Next Implementation Steps (Task 26)
1. Создать `scenarios/` директорию и пример.
2. Реализовать `scenario_runner.py` с валидацией и логированием.
3. Добавить простейший тест `tests/test_scenario_runner.py` с mock-сценарием.
4. Документировать в README ссылку на design.
