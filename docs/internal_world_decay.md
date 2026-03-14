# Internal World: Decay Механика (T-P4-049 Phase 2)

## Концепция

Decay механика реализует "зарастание путей" — постепенное снижение доступности (accessibility) точек памяти, которые давно не посещались. Это создаёт естественную динамику забывания и приоритизации свежих воспоминаний.

## Параметры конфигурации

```python
# config.py
INTERNAL_WORLD_DECAY_ENABLE = 0  # Включить decay (default: выключено)
INTERNAL_WORLD_DECAY_EVERY = 10  # Применять decay каждые N шагов
INTERNAL_WORLD_DECAY_THRESHOLD = 300.0  # Порог времени (сек) для начала decay
INTERNAL_WORLD_DECAY_RATE = 0.95  # Коэффициент decay (умножается на accessibility)
INTERNAL_WORLD_ACCESSIBILITY_THRESHOLD = 0.3  # Минимальный порог для фильтрации
```

## API

### TrajectoryTracker методы

#### `apply_decay(decay_threshold: float, decay_rate: float) -> None`
Применяет decay ко всем точкам, которые не посещались дольше `decay_threshold` секунд.

**Логика:**
- Если `last_visit` is None: проверяется время с момента создания (`timestamp`)
- Если `last_visit` установлен: проверяется время с последнего посещения
- При превышении порога: `accessibility *= decay_rate`
- Результат клэмпится в [0, 1]

**Логирование:**
```json
{
  "event": "internal_world.decay_applied",
  "num_points_decayed": 5,
  "avg_accessibility": 0.7234,
  "total_points": 10
}
```

#### `get_accessible_points(threshold: float = 0.3) -> List[MemoryPoint]`
Возвращает точки с `accessibility > threshold`.

**Использование:**
```python
accessible = tracker.get_accessible_points(threshold=0.3)
# Только точки с accessibility > 0.3
```

#### `maybe_apply_decay(decay_every: int, decay_threshold: float, decay_rate: float) -> None`
Условно применяет decay на основе внутреннего счётчика шагов.

**Логика:**
- Инкрементирует `_step_counter`
- Если `_step_counter % decay_every == 0`: вызывает `apply_decay()`
- Если `decay_every == 0`: decay отключен

## Интеграция

Decay автоматически применяется в `OntogenSystem._update_internal_state()` после добавления новой точки:

```python
if INTERNAL_WORLD_DECAY_ENABLE:
    self.internal_world.maybe_apply_decay(
        decay_every=INTERNAL_WORLD_DECAY_EVERY,
        decay_threshold=INTERNAL_WORLD_DECAY_THRESHOLD,
        decay_rate=INTERNAL_WORLD_DECAY_RATE
    )
```

## Взаимодействие с record_visit()

При посещении точки через `record_visit(point_id)`:
- `visit_count` увеличивается
- `last_visit` обновляется до текущего времени
- `accessibility` сбрасывается в 1.0

Это "освежает" точку и предотвращает её decay до следующего превышения порога.

## Примеры использования

### Включение decay
```bash
export ONT_INTERNAL_WORLD_ENABLE=1
export ONT_INTERNAL_WORLD_DECAY_ENABLE=1
export ONT_INTERNAL_WORLD_DECAY_EVERY=10
```

### Фильтрация доступных точек
```python
# Получить только "свежие" точки
accessible = tracker.get_accessible_points(threshold=0.5)

# Получить все точки (включая заброшенные)
all_points = tracker.get_trajectory()
```

### Ручное применение decay
```python
# Применить decay немедленно
tracker.apply_decay(decay_threshold=300.0, decay_rate=0.95)
```

## Математика

При `decay_rate = 0.95` и применении каждые 10 шагов:
- После 10 шагов: `accessibility = 1.0 * 0.95 = 0.95`
- После 20 шагов: `accessibility = 0.95 * 0.95 = 0.9025`
- После 100 шагов: `accessibility = 0.95^10 ≈ 0.599`
- После 200 шагов: `accessibility = 0.95^20 ≈ 0.358`

Точка становится "недоступной" (< 0.3) примерно через 230 шагов без посещения.

## Безопасность

- **Fail-soft**: Ошибки в decay не прерывают основной цикл
- **Clamp**: `accessibility` всегда в [0, 1]
- **Флаг отключения**: `INTERNAL_WORLD_DECAY_ENABLE=0` полностью отключает механику
- **Логирование**: Все операции decay логируются для наблюдаемости

## Тесты

Покрытие: 7 тестов в `tests/test_internal_world_decay.py`
- `test_decay_reduces_accessibility`: Проверка снижения accessibility
- `test_visit_resets_accessibility`: Проверка сброса при посещении
- `test_get_accessible_points_filters`: Проверка фильтрации
- `test_maybe_apply_decay_scheduling`: Проверка расписания
- `test_decay_respects_last_visit`: Проверка учёта last_visit
- `test_decay_disabled_when_decay_every_zero`: Проверка отключения
- `test_accessibility_bounds`: Проверка границ [0, 1]

Все тесты зелёные ✅

## Статус

**Фаза 2 (Decay механика): ЗАВЕРШЕНА**

Следующая фаза: Semantic Window (контекстное окно с динамическим радиусом)
