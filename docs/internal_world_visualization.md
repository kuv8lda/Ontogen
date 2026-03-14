# Internal World: Visualization (T-P4-049 Phase 4)

## Концепция

Визуализация траектории агента в семантическом пространстве Internal World. Скрипт читает события из `logs/internal_world.jsonl` и создаёт 2D/3D графики с цветовой кодировкой и интерактивностью.

## Скрипт

**Путь**: `scripts/visualize/trajectory_map.py`

**Вход**: `logs/internal_world.jsonl` (события `internal_world.point_added`)

**Выход**:
- `trajectory_map.png` — 2D scatter plot (matplotlib)
- `trajectory_map_3d.png` — 3D scatter plot (matplotlib)
- `trajectory_map_interactive.html` — интерактивный график (plotly)

## Использование

### Базовое использование
```bash
python scripts/visualize/trajectory_map.py
```

### Все режимы сразу
```bash
python scripts/visualize/trajectory_map.py --mode all
```

### Только 2D
```bash
python scripts/visualize/trajectory_map.py --mode 2d --output my_trajectory.png
```

### Цветовая кодировка по accessibility
```bash
python scripts/visualize/trajectory_map.py --color-by accessibility
```

### Без аннотаций
```bash
python scripts/visualize/trajectory_map.py --no-annotate
```

### Кастомный лог
```bash
python scripts/visualize/trajectory_map.py --log logs/custom_world.jsonl
```

## CLI параметры

| Параметр | Значения | Default | Описание |
|----------|----------|---------|----------|
| `--log` | путь | `logs/internal_world.jsonl` | Путь к логу событий |
| `--output` | путь | `trajectory_map.png` | Путь к выходному файлу |
| `--mode` | `2d`, `3d`, `interactive`, `all` | `all` | Режим визуализации |
| `--color-by` | `time`, `accessibility` | `time` | Схема цветовой кодировки |
| `--no-annotate` | флаг | False | Отключить текстовые аннотации |

## Визуальные атрибуты

### 2D режим (matplotlib)

**Координаты**:
- X: PCA Component 1 (первая главная компонента)
- Y: PCA Component 2 (вторая главная компонента)

**Цвет**:
- `time` (default): viridis colormap, от синего (старые) к жёлтому (новые)
- `accessibility`: RdYlGn colormap, от красного (низкая) к зелёному (высокая)

**Размер**: 100 (фиксированный)

**Прозрачность**: 0.6 (полупрозрачные точки)

**Линия траектории**: чёрная, alpha=0.3, соединяет точки в хронологическом порядке

**Маркеры**:
- Start: зелёная звезда (★), размер 300
- Current: красный крест (✖), размер 300

**Аннотации**: каждая 10-я точка, topic_preview (первые 20 символов)

### 3D режим (matplotlib)

**Координаты**:
- X: PCA Component 1
- Y: PCA Component 2
- Z: Accessibility (0..1)

**Цвет**: viridis (по времени) или RdYlGn (по accessibility)

**Остальное**: аналогично 2D

### Интерактивный режим (plotly)

**Координаты**: X, Y, Z (как в 3D)

**Hover tooltip**:
```
<topic_preview>
X: 1.23
Y: -0.45
Accessibility: 0.85
```

**Интерактивность**:
- Zoom: колесо мыши
- Rotate: левая кнопка мыши
- Pan: правая кнопка мыши
- Hover: наведение курсора

## Формат входных данных

Скрипт читает события `internal_world.point_added` из JSONL лога:

```json
{
  "event": "internal_world.point_added",
  "timestamp": "2025-01-20T14:30:45.123456",
  "x": 1.234,
  "y": -0.567,
  "topic_preview": "Первое наблюдение за миром",
  "accessibility": 1.0,
  "point_id": "p1",
  "is_pca_fixed": false
}
```

**Обязательные поля**:
- `event`: должно быть `"internal_world.point_added"`
- `x`, `y`: координаты точки (float)

**Опциональные поля**:
- `topic_preview`: текст темы (default: "")
- `accessibility`: доступность точки (default: 1.0)
- `point_id`: ID точки (для отладки)

## Примеры визуализаций

### Пример 1: Траектория из 50 точек

```bash
python scripts/visualize/trajectory_map.py --mode 2d
```

**Результат**: `trajectory_map.png` с 50 точками, цветовая кодировка по времени, аннотации каждой 5-й точки.

### Пример 2: 3D визуализация с accessibility

```bash
python scripts/visualize/trajectory_map.py --mode 3d --color-by accessibility
```

**Результат**: `trajectory_map_3d.png` с высотой по оси Z = accessibility, цвет от красного (заброшенные) к зелёному (свежие).

### Пример 3: Интерактивная карта

```bash
python scripts/visualize/trajectory_map.py --mode interactive
```

**Результат**: `trajectory_map_interactive.html` — открыть в браузере, можно вращать, зумить, наводить курсор для деталей.

## Производительность

| Количество точек | Время генерации (2D) | Время генерации (3D) | Время генерации (interactive) |
|------------------|----------------------|----------------------|-------------------------------|
| 50 | <1s | <1s | <2s |
| 100 | <1s | <1s | <2s |
| 500 | <2s | <3s | <5s |
| 1000 | <3s | <5s | <10s |

**Примечание**: Для >500 точек рекомендуется использовать sampling (будет добавлено в будущих версиях).

## Безопасность

- **Fail-soft**: Если лог не найден или пуст, скрипт выводит предупреждение и завершается без ошибки
- **Валидация**: Пропускает строки с невалидным JSON или отсутствующими полями `x`, `y`
- **Ограничения**: Нет ограничений на количество точек (может быть медленно при >5000)

## Тесты

Покрытие: 8 тестов в `tests/test_trajectory_visualization.py`

- `test_load_trajectory_events`: Проверка загрузки событий из лога
- `test_plot_trajectory_2d_generation`: Проверка генерации 2D графика
- `test_plot_trajectory_3d_generation`: Проверка генерации 3D графика
- `test_color_mapping_time`: Проверка цветовой кодировки по времени
- `test_color_mapping_accessibility`: Проверка цветовой кодировки по accessibility
- `test_annotation_placement`: Проверка размещения аннотаций
- `test_empty_log_handling`: Проверка обработки пустого лога
- `test_interactive_plot_generation`: Проверка генерации интерактивного графика (если plotly доступен)

Все тесты зелёные ✅

## Статус

**Фаза 4 (Visualization): ЗАВЕРШЕНА**

Следующая фаза: Расширенная память и ветвление (Phase 5)

## Открытые вопросы

Q1. **Sampling для больших траекторий**: Как обрабатывать >5000 точек?
- Вариант A: Отрисовывать все (медленно)
- Вариант B: Sampling последних N точек (быстро, но теряется история)
- Вариант C: Level-of-detail (сложно)
- **Решение**: ОТЛОЖЕНО. MVP работает без ограничений, оптимизация добавится при необходимости.

Q2. **Кластеризация**: Стоит ли автоматически выделять семантические кластеры?
- Вариант A: DBSCAN кластеризация + цветовая кодировка по кластерам
- Вариант B: Ручное выделение через CLI параметры
- **Решение**: ОТЛОЖЕНО. Базовая визуализация достаточна для MVP.

Q3. **Анимация**: Стоит ли добавить replay траектории?
- Вариант A: GIF анимация (простой)
- Вариант B: Plotly animation (интерактивный)
- **Решение**: ОТЛОЖЕНО. Статичные графики достаточны для анализа.

## Интеграция с другими компонентами

### Decay механика
Визуализация автоматически отображает `accessibility` через:
- Цветовую кодировку (`--color-by accessibility`)
- Высоту в 3D режиме (Z = accessibility)

### Semantic Window
Будущее расширение: отрисовка окна видимости на графике (круг с радиусом `current_radius`).

### PCA фиксация
После 50 точек координаты стабильны, визуализация корректно отображает фиксированную проекцию.

## Примеры использования в workflow

### Отладка траектории
```bash
# Запустить систему с Internal World
export ONT_INTERNAL_WORLD_ENABLE=1
python run_ontogen.py

# После 50+ шагов визуализировать
python scripts/visualize/trajectory_map.py --mode all
```

### Анализ decay
```bash
# Включить decay
export ONT_INTERNAL_WORLD_DECAY_ENABLE=1
python run_ontogen.py

# Визуализировать с цветом по accessibility
python scripts/visualize/trajectory_map.py --color-by accessibility
```

### Сравнение траекторий
```bash
# Запустить 2 сессии с разными параметрами
python run_ontogen.py  # session 1
mv logs/internal_world.jsonl logs/session1.jsonl

python run_ontogen.py  # session 2
mv logs/internal_world.jsonl logs/session2.jsonl

# Визуализировать обе
python scripts/visualize/trajectory_map.py --log logs/session1.jsonl --output session1.png
python scripts/visualize/trajectory_map.py --log logs/session2.jsonl --output session2.png
```
