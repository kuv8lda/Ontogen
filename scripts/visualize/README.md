# Visualization Scripts

Скрипты для визуализации метрик и траектории Ontogen.

## Trajectory Map (Internal World)

**Скрипт**: `trajectory_map.py`

Визуализирует траекторию агента в семантическом пространстве Internal World.

### Quick Start

```bash
# Включить Internal World
export ONT_INTERNAL_WORLD_ENABLE=1

# Запустить систему (50+ шагов для осмысленной визуализации)
python run_ontogen.py

# Визуализировать траекторию (все режимы)
python scripts/visualize/trajectory_map.py --mode all
```

### Режимы визуализации

**2D режим** (matplotlib):
```bash
python scripts/visualize/trajectory_map.py --mode 2d
```
Выход: `trajectory_map.png`

**3D режим** (matplotlib):
```bash
python scripts/visualize/trajectory_map.py --mode 3d
```
Выход: `trajectory_map_3d.png`

**Интерактивный режим** (plotly):
```bash
python scripts/visualize/trajectory_map.py --mode interactive
```
Выход: `trajectory_map_interactive.html` (открыть в браузере)

### Цветовая кодировка

**По времени** (default):
```bash
python scripts/visualize/trajectory_map.py --color-by time
```
Цвет: viridis (синий → жёлтый)

**По accessibility**:
```bash
python scripts/visualize/trajectory_map.py --color-by accessibility
```
Цвет: RdYlGn (красный → жёлтый → зелёный)

### Дополнительные опции

**Без аннотаций**:
```bash
python scripts/visualize/trajectory_map.py --no-annotate
```

**Кастомный лог**:
```bash
python scripts/visualize/trajectory_map.py --log logs/custom_world.jsonl
```

**Кастомный выход**:
```bash
python scripts/visualize/trajectory_map.py --output my_trajectory.png
```

### Примеры workflow

**Отладка траектории**:
```bash
# Запустить систему
export ONT_INTERNAL_WORLD_ENABLE=1
python run_ontogen.py

# Визуализировать
python scripts/visualize/trajectory_map.py --mode all
```

**Анализ decay**:
```bash
# Включить decay
export ONT_INTERNAL_WORLD_ENABLE=1
export ONT_INTERNAL_WORLD_DECAY_ENABLE=1
python run_ontogen.py

# Визуализировать с цветом по accessibility
python scripts/visualize/trajectory_map.py --color-by accessibility
```

**Сравнение траекторий**:
```bash
# Сессия 1
python run_ontogen.py
mv logs/internal_world.jsonl logs/session1.jsonl

# Сессия 2
python run_ontogen.py
mv logs/internal_world.jsonl logs/session2.jsonl

# Визуализировать обе
python scripts/visualize/trajectory_map.py --log logs/session1.jsonl --output session1.png
python scripts/visualize/trajectory_map.py --log logs/session2.jsonl --output session2.png
```

### Требования

**Обязательные**:
- matplotlib
- numpy

**Опциональные**:
- plotly (для интерактивного режима)

Установка:
```bash
pip install matplotlib numpy plotly
```

### Формат входных данных

Скрипт читает события `internal_world.point_added` из `logs/internal_world.jsonl`:

```json
{
  "event": "internal_world.point_added",
  "timestamp": "2025-01-20T14:30:45.123456",
  "x": 1.234,
  "y": -0.567,
  "topic_preview": "Первое наблюдение за миром",
  "accessibility": 1.0,
  "point_id": "p1"
}
```

### Производительность

| Точек | 2D | 3D | Interactive |
|-------|----|----|-------------|
| 50 | <1s | <1s | <2s |
| 100 | <1s | <1s | <2s |
| 500 | <2s | <3s | <5s |
| 1000 | <3s | <5s | <10s |

### Документация

Полная документация: `docs/internal_world_visualization.md`

### Тесты

```bash
pytest tests/test_trajectory_visualization.py -v
```

8 тестов, все зелёные ✅

---

## Другие скрипты

**Scenario Heatmap**: `scenario_heatmap.py`  
Визуализирует результаты сценариев в виде тепловой карты.

**Aggregate Metrics**: `aggregate_metrics.py`  
Агрегирует метрики для dashboard.

**Generate Sample Metrics**: `generate_sample_metrics.py`  
Генерирует тестовые метрики для отладки визуализаций.
