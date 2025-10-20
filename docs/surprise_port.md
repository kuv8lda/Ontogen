# SurprisePort (T-P1-012)

## Цели
- Изоляция извлечения и нормализации сюрприза от монолитного `_update_internal_state`.
- Подготовка к будущему разделению понятий `surprise` (сырое измерение / surprisal) и `prediction_error` (ошибка модели ожиданий).
- Централизованная точка эволюции формулы без каскада изменений в динамике.

## Текущая модель (v0)
| Понятие | Определение | Диапазон | Источник |
|---------|-------------|----------|----------|
| surprise_raw | `brain.last_surprise` (если доступно) | `>=0` (не ограничено сверху) | backend / эвристика |
| surprise_norm | `clamp( surprise_raw / divisor, 0..1 )` | `[0,1]` | SurprisePort `_normalize` |
| prediction_error | alias surprise_norm | `[0,1]` | Пока совпадает | 

`divisor` по умолчанию = 20.0 (совместимо с прежней динамикой). Выбор 20 обеспечивает плавное насыщение при typical surprise 0..20.

## Интерфейс
```python
sp = SurprisePort(divisor=20.0, struct_logger=_struct_log)
out = sp.acquire(brain)
# out: {surprise_raw, surprise_norm, prediction_error, source, reason}
last = sp.get_last()
```

Методы:
- `acquire(brain, tokens=None, logprobs=None)` — извлекает сырое значение (legacy: `brain.last_surprise`). Будущие версии будут вычислять из токенов и логвероятностей.
- `get_last()` — dataclass snapshot.
- `reset()` — сброс значений.
- `snapshot()` — словарь для быстрой сериализации.

## Интеграция
- За флагом `ONT_SURPRISE_PORT_ENABLED` (см. `feature_flags`).
- При включении: `_update_internal_state` вызывает `sp.acquire()` и зеркалит `surprise_raw` в `_last_surprise` для обратной совместимости.
- Unified metrics emitter теперь использует `surprise_norm` и `prediction_error` из порта.

## Логирование
Используется структурный логгер (если доступен) для служебных событий:
- `surprise.port.init` — инициализация
- `surprise.port.acquire.error` — исключения извлечения

## План эволюции (v1+)
1. Добавить использование токенов и логвероятностей при наличии: `surprise_raw = -mean(log p(token))` или более стабильная энтропийная метрика.
2. Ввести адаптивный `divisor` (экспоненциальное сглаживание среднего surprise_raw) чтобы нормализация сохраняла чувствительность.
3. Разделить `prediction_error` через модель ожиданий состояния (например, предсказание следующей эмоции / распределения параметров).
4. Добавить поле `surprise_reason` / `surprise_source` в unified metrics schema v2 (документировать bump).
5. Отчёт о дрифтe масштаба: эвент при систематическом clamp >10% шагов подряд.

## Безопасность и стабильность
- Все вычисления обёрнуты в fail-soft блоки; при ошибке значения не обновляются.
- Нормализация строго ограничивает `[0,1]`, исключая выбросы в динамике любопытства.
- Лёгкая замена: можно отключить флагом без перезаписи ядра.

## Тестирование
`tests/test_surprise_port.py`:
- Проверка нормализации и клампа (серия значений: 0,10,25,-5,100 => norm: 0,0.5,1,0,1)
- Сброс `reset()`.
- Интеграция с `OntogenSystem` при установленном флаге.

## Ограничения
- Нет собственных вычислений по токенам (ещё legacy mirror).
- Нет адаптивного масштаба / распределений скорее чем фикс. divisor.
- prediction_error неотличим от surprise_norm.

## Следующие шаги
- (T-P1-013) Расширение unified metrics: добавить поля и bump schema minor.
- Внедрить адаптивный divisor на основе EMA/percentile.
- Внедрить отдельный порт прогнозов для истинного prediction error.
