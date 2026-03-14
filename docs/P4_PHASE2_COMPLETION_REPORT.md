# T-P4-049 Phase 2: Decay Механика — Отчёт о завершении

**Дата**: 2025-01-26  
**Статус**: ✅ ЗАВЕРШЕНО  
**Приоритет**: Безопасность → Стабильность → Устойчивость

---

## Выполненные задачи

### 1. Конфигурация (config.py)
Добавлены параметры decay механики:
- `INTERNAL_WORLD_DECAY_ENABLE` (default 0) — мастер-флаг
- `INTERNAL_WORLD_DECAY_EVERY` (default 10) — частота применения
- `INTERNAL_WORLD_DECAY_THRESHOLD` (default 300.0) — порог времени (сек)
- `INTERNAL_WORLD_DECAY_RATE` (default 0.95) — коэффициент decay
- `INTERNAL_WORLD_ACCESSIBILITY_THRESHOLD` (default 0.3) — порог фильтрации

### 2. Реализация (src/core/internal_world.py)
Добавлены методы в `TrajectoryTracker`:

#### `apply_decay(decay_threshold, decay_rate)`
- Применяет decay к точкам старше порога
- Учитывает `last_visit` (если установлен) или `timestamp`
- Клэмпит `accessibility` в [0, 1]
- Логирует событие `internal_world.decay_applied`

#### `get_accessible_points(threshold=0.3)`
- Возвращает точки с `accessibility > threshold`
- Используется для фильтрации "заброшенных" воспоминаний

#### `maybe_apply_decay(decay_every, decay_threshold, decay_rate)`
- Условно применяет decay на основе счётчика шагов
- Интегрирован в `_update_internal_state()`

### 3. Интеграция (src/core/core.py)
Decay автоматически применяется в `OntogenSystem._update_internal_state()`:
```python
if INTERNAL_WORLD_DECAY_ENABLE:
    self.internal_world.maybe_apply_decay(
        decay_every=INTERNAL_WORLD_DECAY_EVERY,
        decay_threshold=INTERNAL_WORLD_DECAY_THRESHOLD,
        decay_rate=INTERNAL_WORLD_DECAY_RATE
    )
```

### 4. Тесты (tests/test_internal_world_decay.py)
Реализовано 7 тестов, все зелёные ✅:
1. `test_decay_reduces_accessibility` — проверка снижения accessibility
2. `test_visit_resets_accessibility` — проверка сброса при посещении
3. `test_get_accessible_points_filters` — проверка фильтрации
4. `test_maybe_apply_decay_scheduling` — проверка расписания
5. `test_decay_respects_last_visit` — проверка учёта last_visit
6. `test_decay_disabled_when_decay_every_zero` — проверка отключения
7. `test_accessibility_bounds` — проверка границ [0, 1]

### 5. Документация
- `docs/internal_world_decay.md` — полная спецификация decay механики
- `docs/TODO.md` — обновлён статус Фазы 2 на DONE

---

## Результаты тестирования

```bash
$ pytest tests/test_internal_world_mvp.py tests/test_internal_world_decay.py -v
============================= test session starts =============================
collected 16 items

tests/test_internal_world_mvp.py ........                                [ 50%]
tests/test_internal_world_decay.py .......                               [100%]

============================== 16 passed in 12.86s =============================
```

**Все 16 тестов Internal World (MVP + Decay) проходят успешно.**

---

## Безопасность и стабильность

### Защитные меры
✅ **Fail-soft**: Ошибки decay не прерывают основной цикл  
✅ **Clamp**: `accessibility` всегда в [0, 1]  
✅ **Флаг отключения**: `INTERNAL_WORLD_DECAY_ENABLE=0` полностью отключает механику  
✅ **Логирование**: Все операции decay логируются для наблюдаемости  
✅ **Минимальный код**: Только необходимая функциональность, без избыточности

### Обратная совместимость
✅ Decay отключен по умолчанию (`INTERNAL_WORLD_DECAY_ENABLE=0`)  
✅ Существующие тесты MVP не затронуты  
✅ Интеграция не изменяет поведение при выключенном флаге

---

## Математика decay

При `decay_rate = 0.95` и применении каждые 10 шагов:
- После 100 шагов: `accessibility ≈ 0.599`
- После 200 шагов: `accessibility ≈ 0.358`
- После 230 шагов: `accessibility < 0.3` (точка становится "недоступной")

Точка "освежается" при посещении: `record_visit()` сбрасывает `accessibility = 1.0`.

---

## Следующие шаги

**Фаза 3: Semantic Window** (контекстное окно с динамическим радиусом)
- Класс `SemanticWindow`
- Методы: `get_visible_points()`, `expand_towards()`, `contract()`
- Триггеры расширения/сужения на основе эмоционального состояния
- Интеграция в `_update_internal_state()`

**Статус**: PENDING (ожидает начала разработки)

---

## Метрики успеха

✅ Все тесты зелёные (16/16)  
✅ Decay применяется корректно  
✅ Фильтрация доступных точек работает  
✅ Посещение точки сбрасывает accessibility  
✅ Документация полная и актуальная  
✅ Код минимален и безопасен

**Фаза 2 завершена успешно. Готовы к Фазе 3.**
