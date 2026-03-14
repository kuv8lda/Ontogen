# Emergent Height: Z-координата из семантических отношений

**Статус**: ✅ COMPLETED  
**Дата**: 2025-01-26  
**Задача**: T-P4-049 Phase 5 (Z-axis)

## Философия

Высота (Z-координата) **возникает** из самих семантических отношений, а не навязывается извне. Это естественная стратификация сознания, где:

- **Верхние слои** (Z > 0.5): абстрактные концепции, мета-познание, творческие инсайты
- **Средние слои** (-0.3 < Z < 0.3): социальные взаимодействия, практические навыки, эмоциональные переживания
- **Нижние слои** (Z < -0.5): биологические потребности, физические объекты, пространственные концепты

## Архитектурное решение

### Класс EmergentHeight

```python
class EmergentHeight:
    def __init__(self):
        self.earth_center: Optional[np.ndarray] = None  # "Земля"
        self.sky_center: Optional[np.ndarray] = None    # "Небо"
        self.is_calibrated = False
        
    def auto_calibrate(self, points: List[MemoryPoint]) -> None:
        """Автокалибровка после 50+ точек."""
        # Находим конкретные концепты (короткие слова) → earth_center
        # Находим абстрактные концепты (длинные слова) → sky_center
        
    def calculate_z(self, embedding: np.ndarray, topic_text: str, 
                   emotional_state: Optional[Dict]) -> float:
        """Вычисляет Z из семантики."""
        # 1. Гравитация к якорям (60%)
        gravity_component = (sky_gravity - earth_gravity) * 0.6
        
        # 2. Уровень абстракции (30%)
        abstraction_component = self._calculate_abstraction(embedding) * 0.3
        
        # 3. Эмоциональная плавучесть (10%)
        buoyancy_component = self._calculate_buoyancy(emotional_state) * 0.1
        
        return clamp(gravity_component + abstraction_component + buoyancy_component, -1, 1)
```

### Автокалибровка гравитационных центров

**"Земля"** (earth_center):
- Кластер конкретных, материальных, тяжелых концептов
- Эвристика: короткие слова, низкая абстракция
- Примеры: "камень", "стол", "вода"

**"Небо"** (sky_center):
- Кластер абстрактных, легких, духовных концептов
- Эвристика: длинные слова, высокая абстракция
- Примеры: "философия", "математика", "сознание"

### Компоненты вычисления Z

#### 1. Семантическая гравитация (60%)

```python
sky_gravity = cosine_similarity(embedding, sky_center)
earth_gravity = cosine_similarity(embedding, earth_center)
gravity_component = (sky_gravity - earth_gravity) * 0.6
```

#### 2. Уровень абстракции (30%)

Вычисляется через **семантическую плотность**:
- Высокая плотность (много похожих концептов рядом) = конкретность = низкий Z
- Низкая плотность (изолированный концепт) = абстрактность = высокий Z

```python
avg_distance = mean([distance(embedding, p.embedding) for p in calibration_points])
abstraction = tanh((avg_distance - median_distance) / median_distance)
```

#### 3. Эмоциональная плавучесть (10%)

```python
buoyancy = (valence - arousal * 0.5)
# Высокая valence + низкий arousal = легкость (положительный Z)
# Низкая valence + высокий arousal = тяжесть (отрицательный Z)
```

## Примеры естественной стратификации

| Концепт | Гравитация | Абстракция | Эмоции | Z | Слой |
|---------|-----------|-----------|--------|---|------|
| "камень" | ↓ земля | конкретен | тяжелый | -0.8 | Нижний |
| "океан" | ↓ земля | конкретен | глубокий | -0.3 | Средний |
| "дружба" | ↑ небо | средняя | легкая | +0.2 | Средний |
| "философия" | ↑ небо | абстрактна | легкая | +0.6 | Верхний |
| "облако" | ↑ небо | конкретен | легкое | +0.7 | Верхний |

## Интеграция с TrajectoryTracker

```python
class TrajectoryTracker:
    def __init__(self, enable_emergent_height: bool = False):
        self.emergent_height = EmergentHeight() if enable_emergent_height else None
        
    def add_point(self, topic_text: str, embedding: np.ndarray, 
                 metadata: Optional[Dict] = None) -> MemoryPoint:
        # Вычисляем X, Y через PCA
        x, y = self._compute_coordinates(embedding)
        
        # Вычисляем Z через EmergentHeight
        z = 0.0
        if self.emergent_height:
            if len(self.points) == 50:
                self.emergent_height.auto_calibrate(self.points)
            
            if self.emergent_height.is_calibrated:
                emotional_state = metadata.get("emotional_state") if metadata else None
                z = self.emergent_height.calculate_z(embedding, topic_text, emotional_state)
        
        point = MemoryPoint(x=x, y=y, z=z, ...)
        
        # Рекалибровка каждые 100 точек
        if len(self.points) % 100 == 0:
            self.emergent_height.recalibrate(self.points)
        
        return point
```

## Включение через config

```python
# config.py
INTERNAL_WORLD_ENABLE = os.getenv('ONT_INTERNAL_WORLD_ENABLE', '0') in ('1', 'true', 'True')
INTERNAL_WORLD_EMERGENT_HEIGHT = os.getenv('ONT_INTERNAL_WORLD_EMERGENT_HEIGHT', '0') in ('1', 'true', 'True')
```

```bash
# Включение
export ONT_INTERNAL_WORLD_ENABLE=1
export ONT_INTERNAL_WORLD_EMERGENT_HEIGHT=1
```

## Логирование

### internal_world.point_added
```json
{
  "event": "internal_world.point_added",
  "point_id": "p123",
  "x": 2.45,
  "y": -1.32,
  "z": 0.67,
  "topic_preview": "философия сознания...",
  "emergent_height_enabled": true
}
```

### emergent_height.calibrated
```json
{
  "event": "emergent_height.calibrated",
  "num_points": 50,
  "earth_samples": 16,
  "sky_samples": 16
}
```

### emergent_height.recalibrated
```json
{
  "event": "emergent_height.recalibrated",
  "total_points": 200
}
```

## Тестирование

**Файлы**:
- `tests/test_emergent_height.py` (13 тестов)
- `tests/test_internal_world_phase5.py` (10 тестов)

**Покрытие**: 23/23 зелёных (100%)

**Ключевые тесты**:
- `test_auto_calibrate_with_sufficient_points` — калибровка работает
- `test_calculate_z_after_calibration` — Z в диапазоне [-1, 1]
- `test_calculate_z_with_emotional_state` — эмоции влияют на Z
- `test_gravity_toward` — косинусное сходство корректно
- `test_trajectory_tracker_with_emergent_height` — интеграция работает

## Преимущества

✅ **Естественность**: Высота emerges из реальных семантических отношений  
✅ **Адаптивность**: Система сама определяет что для неё "верх" и "низ"  
✅ **Консистентность**: Связанные концепты находятся на схожих высотах  
✅ **Масштабируемость**: Не требует словарей, работает на любых языках  
✅ **Интуитивность**: "Глубокие мысли" действительно глубокие, "высокие материи" высокие

## Будущие расширения

### Динамический размер точек
```python
size = point.calculate_size()  # Из visit_count, attachments, emotional_trace
```

### 3D визуализация
```bash
python scripts/visualize/trajectory_map.py --mode 3d --color-by accessibility
```

### Альтернативные реальности
Использование Z для стратификации веток (верхние слои = абстрактные альтернативы).

## Ссылки

- **Спецификация**: `docs/P4_PHASE5_PROGRESS.md`
- **Код**: `src/core/emergent_height.py`, `src/core/internal_world.py`
- **Тесты**: `tests/test_emergent_height.py`
- **Визуализация**: `scripts/visualize/trajectory_map.py`

---

**Автор**: Amazon Q  
**Версия**: 1.0  
**Статус**: Production Ready
