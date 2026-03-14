# Internal World: Semantic Window (T-P4-049 Phase 3)

## Концепция

Semantic Window — это динамическое контекстное окно, которое определяет область видимости агента в семантическом пространстве. Окно автоматически расширяется при обнаружении семантически близких точек на границе и сужается при низком arousal, trust или угрозе.

## Параметры конфигурации

```python
# config.py
INTERNAL_WORLD_WINDOW_BASE_RADIUS = 5.0  # Базовый радиус видимости
INTERNAL_WORLD_WINDOW_EXPANSION_RATE = 0.5  # Скорость расширения
INTERNAL_WORLD_WINDOW_CONTRACTION_RATE = 0.08  # Скорость сужения
```

## API

### Класс SemanticWindow

#### Поля
- `base_radius` (float): Базовый радиус видимости (default 5.0)
- `current_radius` (float): Текущий радиус (динамический)
- `center_point` (MemoryPoint|None): Центр окна (текущая позиция агента)

#### Методы

##### `get_visible_points(trajectory: TrajectoryTracker, accessibility_threshold: float = 0.3) -> List[MemoryPoint]`
Возвращает точки в пределах `current_radius` от `center_point`, отфильтрованные по `accessibility`.

**Использование:**
```python
visible = window.get_visible_points(trajectory, accessibility_threshold=0.3)
# Только точки с accessibility > 0.3 и distance <= current_radius
```

##### `expand_towards(target_point: MemoryPoint, reason: str, expansion_rate: float = 0.5) -> None`
Расширяет окно в направлении `target_point`.

**Логирование:**
```json
{
  "event": "internal_world.window.expanded",
  "old_radius": 5.0,
  "new_radius": 5.5,
  "reason": "semantic_boundary",
  "target_point_id": "p42"
}
```

##### `contract(reason: str, rate: float = 0.08) -> None`
Уменьшает `current_radius` на `rate` (min = `base_radius * 0.5`).

**Логирование:**
```json
{
  "event": "internal_world.window.contracted",
  "old_radius": 5.5,
  "new_radius": 5.42,
  "reason": "low_arousal"
}
```

##### `update_center(new_center: MemoryPoint) -> None`
Перемещает центр окна на новую точку.

##### `maybe_expand_towards_boundary(trajectory: TrajectoryTracker, new_point: MemoryPoint, similarity_threshold: float = 0.7, expansion_rate: float = 0.5) -> None`
Условно расширяет окно если новая точка семантически близка к существующей точке на границе.

**Логика:**
1. Находит точки на границе (distance ≈ current_radius ± 10%)
2. Вычисляет cosine similarity между `new_point` и каждой boundary point
3. Если similarity > threshold → вызывает `expand_towards()`

**Параметры:**
- `similarity_threshold`: Порог cosine similarity (default 0.7)
- `expansion_rate`: Величина расширения (default 0.5)

##### `maybe_contract_on_state(arousal: float, trust: float, intent: str) -> None`
Условно сужает окно на основе внутреннего состояния.

**Триггеры сужения:**
- `arousal < 0.3` → `contract(reason='low_arousal', rate=0.08)`
- `trust < 0.4` → `contract(reason='low_trust', rate=0.12)`
- `intent == 'threat'` → `contract(reason='threat_response', rate=0.2)`

## Интеграция

Semantic Window автоматически обновляется в `OntogenSystem._update_internal_state()` после добавления новой точки:

```python
if INTERNAL_WORLD_ENABLE and self.internal_world:
    new_point = self.internal_world.add_point(...)
    
    if new_point and self.semantic_window:
        # Перемещаем центр на новую точку
        self.semantic_window.update_center(new_point)
        
        # Проверяем расширение
        self.semantic_window.maybe_expand_towards_boundary(
            trajectory=self.internal_world,
            new_point=new_point,
            similarity_threshold=0.7,
            expansion_rate=0.5
        )
        
        # Проверяем сужение
        self.semantic_window.maybe_contract_on_state(
            arousal=self.internal_state.get('arousal'),
            trust=self.internal_state.get('trust'),
            intent=self._last_intent
        )
```

## Примеры использования

### Включение Semantic Window
```bash
export ONT_INTERNAL_WORLD_ENABLE=1
export ONT_INTERNAL_WORLD_WINDOW_BASE_RADIUS=5.0
```

### Получение видимых точек
```python
# Получить только "свежие" точки в пределах окна
visible = window.get_visible_points(trajectory, accessibility_threshold=0.5)

# Получить все точки (включая заброшенные)
all_visible = window.get_visible_points(trajectory, accessibility_threshold=0.0)
```

### Ручное управление окном
```python
# Расширить окно
window.expand_towards(target_point, reason='manual_expansion', expansion_rate=1.0)

# Сузить окно
window.contract(reason='manual_contraction', rate=0.5)
```

## Математика

### Расширение
При `expansion_rate = 0.5`:
- `current_radius = current_radius + expansion_rate`
- Пример: 5.0 → 5.5 → 6.0 → ...

### Сужение
При `rate = 0.08`:
- `current_radius = max(base_radius * 0.5, current_radius - rate)`
- Пример: 5.0 → 4.92 → 4.84 → ... → 2.5 (min)

### Cosine Similarity
```python
similarity = dot(emb1, emb2) / (norm(emb1) * norm(emb2))
```
- Диапазон: [-1, 1]
- Порог 0.7 означает "семантически близкие" концепции

## Безопасность

- **Fail-soft**: Ошибки в window операциях не прерывают основной цикл
- **Bounds**: `current_radius` всегда в [base_radius * 0.5, ∞)
- **Флаг отключения**: `INTERNAL_WORLD_ENABLE=0` полностью отключает механику
- **Логирование**: Все операции window логируются для наблюдаемости

## Тесты

Покрытие: 8 тестов в `tests/test_internal_world_window.py`
- `test_window_expansion_on_similarity`: Проверка расширения при близости
- `test_window_contraction_on_low_arousal`: Проверка сужения при низком arousal
- `test_window_contraction_on_low_trust`: Проверка сужения при низком trust
- `test_window_contraction_on_threat`: Проверка резкого сужения при угрозе
- `test_window_bounds`: Проверка минимальных границ
- `test_get_visible_points`: Проверка фильтрации по радиусу
- `test_window_no_expansion_without_boundary_points`: Проверка отсутствия расширения без boundary points
- `test_window_filters_inaccessible_points`: Проверка фильтрации по accessibility

Все тесты зелёные ✅

## Статус

**Фаза 3 (Semantic Window): ЗАВЕРШЕНА**

Следующая фаза: Визуализация (3D интерактивная карта траектории)

## Открытые вопросы

Q1. **Адаптивный expansion_rate**: Стоит ли делать скорость расширения зависимой от curiosity?
- Вариант A: Фиксированный rate (текущая реализация, простая)
- Вариант B: `rate = base_rate * (1 + curiosity)` (более динамичная)
- **Решение**: ОТЛОЖЕНО. MVP использует фиксированный rate, адаптивность добавим после экспериментов.

Q2. **Множественные триггеры сужения**: Что если одновременно low arousal И low trust?
- Текущая реализация: применяется только первый триггер (early return)
- Альтернатива: аккумулировать rate и применить один раз
- **Решение**: Текущая реализация достаточна для MVP, приоритет = первый триггер.

Q3. **Интеграция с decay**: Должны ли заброшенные точки (low accessibility) влиять на размер окна?
- Вариант A: Игнорировать (текущая реализация)
- Вариант B: Сужать окно если много заброшенных точек внутри
- **Решение**: ОТЛОЖЕНО. Текущая фильтрация по accessibility достаточна.
