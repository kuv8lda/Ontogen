# T-AUTONOMOUS-002: Adaptive Goal Formation — Completion Report

**Дата**: 2025-01-26  
**Статус**: ✅ COMPLETED  
**Тесты**: 12/12 (100% зелёные)

## Цель

Вероятностная генерация целей из потребностей через LLM без шаблонов.

## Реализация

**Модуль**: `src/core/adaptive_goal_system.py`

### Ключевые особенности

1. **Вероятностное формирование** (не пороги):
   ```python
   p_form = discomfort * 0.5
   if random.random() < p_form:
       form_goal()
   ```

2. **LLM синтез** (не шаблоны):
   - Анализ паттернов из памяти
   - Генерация конкретной цели через LLM
   - Fallback на простые цели для тестов

3. **Оценка сложности**:
   - Длина текста + количество действий
   - Непрерывная шкала 0..1

4. **Адаптивная длительность**:
   - `short` (< 5 шагов)
   - `medium` (5-15 шагов)
   - `long` (> 15 шагов)

5. **Прогресс-трекинг**:
   - Прогресс = удовлетворение потребности
   - Вероятностное достижение (не жёсткий порог)

## Структура цели

```python
{
    'text': 'Создать что-то своё',
    'need': 'expression',
    'complexity': 0.6,
    'duration': 'medium',
    'created_at': 1706284800.0,
    'progress': 0.0
}
```

## Тесты (12)

### Базовые (4)
- ✅ Инициализация
- ✅ Вероятностное формирование
- ✅ Структура цели
- ✅ История целей

### Генерация (3)
- ✅ Fallback цели без LLM
- ✅ Разные потребности → разные цели
- ✅ Оценка сложности

### Прогресс (3)
- ✅ Оценка длительности
- ✅ Оценка прогресса
- ✅ Вероятностное достижение

### Поведение (2)
- ✅ Отказ от цели
- ✅ Отсутствие жёстких порогов

## Философия

**Нет шаблонов** — цели генерируются через анализ опыта:
- Не "если expression < 0.3, то цель = 'создать картину'"
- А "анализ памяти → LLM синтез → уникальная цель"

**Вероятностно** — даже при низком дискомфорте могут формироваться цели (с низкой вероятностью).

## Пример использования

```python
goals = AdaptiveGoalSystem()
needs = NeedsSystem()

# Обновление потребностей
needs.update(dt=1.0, context={'arousal': 0.5})
discomfort = needs.get_discomfort()
dominant = needs.get_dominant_need()

# Вероятностное формирование цели
goal = goals.maybe_form_goal(
    discomfort=discomfort,
    memory_context=memory.get_recent_memories(5),
    dominant_need=dominant,
    llm=brain
)

if goal:
    print(f"Новая цель: {goal['text']}")
    print(f"Сложность: {goal['complexity']:.2f}")
    print(f"Длительность: {goal['duration']}")
```

## Интеграция

Готов к интеграции в `OntogenSystem`:
```python
self.goals = AdaptiveGoalSystem()

# В автономном цикле
goal = self.goals.maybe_form_goal(
    discomfort=self.needs.get_discomfort(),
    memory_context=self.memory.get_recent_memories(5),
    dominant_need=self.needs.get_dominant_need(),
    llm=self.brain
)
```

## Следующий шаг

**T-AUTONOMOUS-003**: Self-Model with Interpretation (интерпретация эмоций, эмерджентные черты)

## Метрики

- **Модули**: 1 (`adaptive_goal_system.py`)
- **Тесты**: 12 (100% зелёные)
- **Строк кода**: ~150
- **Время разработки**: 1 час

## Итого Неделя 1

- ✅ T-AUTONOMOUS-001: Needs System (15 тестов)
- ✅ T-AUTONOMOUS-002: Adaptive Goals (12 тестов)
- **Всего**: 27 тестов (100% зелёные)
