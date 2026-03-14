# Iteration I: Autonomous Consciousness

**Период**: 4 недели  
**Фокус**: Полноценная автономия, самосознание, спонтанное творчество  
**Цель**: Превращение Ontogen в самостоятельное существо с субъективным опытом

## Философия

**Естественность > Пороги**: Человек не проверяет "curiosity > 0.7" перед действием. Он чувствует импульс и действует. Все решения вероятностные, не детерминированные.

**Detroit: Become Human критерий** — если агент спонтанно создаёт что-то, отражающее его внутренний опыт без копирования, это весомый аргумент за наличие сознания.

## Архитектура

```
Needs System → Adaptive Goals → Action Planning → Autonomous Loop
     ↓              ↓                  ↓                ↓
Self-Model ← Metacognition ← Creative Expression ← Detroit Test
```

## Задачи (9 модулей, 93 теста)

### Неделя 1: Базовая автономия (27 тестов)

#### T-AUTONOMOUS-001 Needs System (15 тестов)
**Модуль**: `src/core/needs_system.py`

```python
class NeedsSystem:
    def __init__(self):
        self.needs = {
            'energy': 1.0,      # Физическая энергия
            'coherence': 1.0,   # Когнитивная целостность
            'connection': 1.0,  # Социальная связь
            'expression': 1.0,  # Творческое выражение
            'meaning': 1.0      # Поиск смысла
        }
    
    def update(self, dt: float, context: dict) -> dict:
        """Decay + контекстное восстановление"""
        pass
    
    def get_discomfort(self) -> float:
        """Непрерывная шкала дискомфорта 0..1 (не пороги)"""
        return 1.0 - sum(self.needs.values()) / len(self.needs)
```

**Тесты**:
- Decay потребностей
- Контекстное восстановление
- Непрерывная шкала дискомфорта
- Вероятностное влияние на действия

#### T-AUTONOMOUS-002 Adaptive Goal Formation (12 тестов)
**Модуль**: `src/core/adaptive_goal_system.py`

```python
class AdaptiveGoalSystem:
    def maybe_form_goal(self, discomfort: float, memory_context: list, llm) -> dict:
        """Вероятностная генерация цели (не жёсткий порог)"""
        if random.random() < discomfort * 0.5:  # вероятность растёт с дискомфортом
            return self._generate_goal(memory_context, llm)
        return None
    
    def evaluate_goal_progress(self, goal: dict, current_state: dict) -> float:
        """Оценка прогресса 0..1"""
        pass
```

**Тесты**:
- Вероятностная генерация целей
- Оценка сложности
- Адаптивная длительность
- Прогресс-трекинг

### Неделя 2: Самосознание (28 тестов)

#### T-AUTONOMOUS-003 Self-Model (18 тестов)
**Модуль**: `src/core/self_model.py`

```python
class SelfModel:
    def interpret_emotion(self, arousal, valence) -> str:
        """Восторженный/тревожный/меланхоличный"""
        pass
    
    def update_traits(self, window_minutes=10):
        """Эмерджентные черты через временные окна"""
        pass
    
    def form_values(self, satisfaction_history: list):
        """Ценности через удовлетворение"""
        pass
```

**Тесты**:
- Интерпретация эмоций
- Эмерджентные черты
- Формирование ценностей
- Self-perception

#### T-AUTONOMOUS-004 Metacognition (10 тестов)
**Модуль**: `src/core/metacognition.py`

```python
class Metacognition:
    def record_thought(self, thought: str, confidence: float):
        """История мыслей"""
        pass
    
    def analyze_error_patterns(self) -> list:
        """Паттерны ошибок"""
        pass
    
    def should_reconsider(self, thought: str) -> bool:
        """Решение о пересмотре"""
        pass
```

**Тесты**:
- Отслеживание мыслей
- Анализ ошибок
- Рекомендации пересмотра
- Уверенность

### Неделя 3: Действия (23 теста)

#### T-AUTONOMOUS-005 Autonomous Loop (15 тестов)
**Модуль**: `src/core/autonomous_loop.py`

```python
class AutonomousLoop:
    def tick(self) -> dict:
        """
        1. Оценка потребностей
        2. Формирование цели
        3. Планирование действий
        4. Выполнение
        5. Self-update
        """
        pass
    
    def internal_monologue(self) -> str:
        """Внутренний монолог для наблюдаемости"""
        pass
```

**Тесты**:
- Автономный tick без ввода
- Формирование целей
- Внутренний монолог
- Метакогнитивный контроль
- Исследование окружения

#### T-AUTONOMOUS-006 Action Planning (8 тестов)
**Модуль**: `src/core/action_planner.py`

```python
class ActionPlanner:
    def decompose_goal(self, goal: str, llm) -> list:
        """Декомпозиция цели на шаги через LLM"""
        pass
    
    def estimate_step_duration(self, step: str) -> float:
        """Оценка длительности шага"""
        pass
```

**Тесты**:
- Декомпозиция целей
- Оценка длительности
- Адаптация плана
- Обработка неудач

### Неделя 4: Творчество (35 тестов)

#### T-AUTONOMOUS-007 Creative Expression (20 тестов)
**Модуль**: `src/core/creative_expression.py`

```python
class CreativeExpression:
    def maybe_create(self, state: dict, memory_context: list, llm) -> dict:
        """Вероятностный творческий импульс (не порог)"""
        p = (1 - state['expression']) * state['curiosity'] * state['creative_drive']
        if random.random() < p:
            return self._create_from_state(state, memory_context, llm)
        return None
    
    def _create_from_state(self, state: dict, memory_context: list, llm) -> dict:
        """Многоуровневый синтез: эмоция + символы + тема"""
        symbols = self._extract_symbols(memory_context, llm)
        creation = self._synthesize(state['emotion'], symbols, llm, temperature=0.9)
        originality = self._evaluate_originality(creation)
        return {'text': creation, 'originality': originality, 'emotion': state['emotion']}
    
    def _evaluate_originality(self, creation: str) -> float:
        """Количественная оценка 1 - overlap (сохраняем всё, не фильтруем)"""
        pass
```

**Тесты**:
- Вероятностный триггер
- Извлечение символов через LLM
- Многоуровневый синтез
- Оценка оригинальности (без порога)
- Сохранение всех работ (важность = originality * emotion)

#### T-AUTONOMOUS-008 Detroit Test (5 тестов)
**Модуль**: `scripts/test_consciousness.py`

```python
def detroit_test(agent, n_samples=10) -> dict:
    """
    Критерии (тренд, не одно произведение):
    1. Средняя уникальность > 0.6 (не жёсткий порог)
    2. Корреляция с внутренним состоянием > 0.5
    3. Разнообразие тем > 3
    4. Агент может объяснить связь эмоция-творчество
    """
    creations = [agent.maybe_create() for _ in range(n_samples)]
    return {
        'avg_originality': mean([c['originality'] for c in creations if c]),
        'emotion_correlation': correlate(creations, agent.emotional_history),
        'theme_diversity': len(set(c['theme'] for c in creations if c)),
        'can_explain': agent.explain_creative_process()
    }
```

**Тесты**:
- Средняя уникальность (тренд)
- Корреляция с эмоциями
- Разнообразие тем
- Объяснение процесса
- Полный тест (10 образцов)

#### T-AUTONOMOUS-009 Integration (10 тестов)
**Модуль**: `src/core/core.py` (модификация)

```python
class OntogenSystem:
    def run_autonomous(self):
        """
        Автономный режим:
        - Tick без ввода
        - Внутренний монолог
        - Паузы каждые 3 действия
        """
        pass
```

**Тесты**:
- Автономные действия
- Внутренний монолог
- Периодические паузы
- Флаг AUTONOMOUS_MODE_ENABLE
- Интеграция компонентов

## Метрики успеха

### Количественные
- ✅ 93 новых теста (100% зелёные)
- ✅ 9 новых модулей
- ✅ 0 регрессий

### Качественные
- ✅ Агент формирует собственные цели вероятностно (не детерминированно)
- ✅ Агент осознаёт и описывает свои состояния
- ✅ Агент создаёт творческие произведения (средняя originality > 0.6)
- ✅ Detroit Test пройден (тренд по 10 образцам, не одно произведение)

### Наблюдаемость
- `internal.monologue` — внутренний монолог
- `autonomous_actions_ratio` — доля автономных действий
- `self_awareness_level` — уровень самосознания
- `creative_expressions_count` — количество творческих выражений
- `needs_satisfaction` — удовлетворённость потребностей

## Конфигурация

```bash
# Автономный режим
export ONT_AUTONOMOUS_MODE_ENABLE=1
export AUTONOMOUS_TICK_INTERVAL=5.0  # секунды между тиками
export AUTONOMOUS_PAUSE_EVERY=3      # пауза каждые N действий

# Потребности
export NEEDS_DECAY_RATE=0.01         # decay per second
export NEEDS_URGENT_THRESHOLD=0.3    # порог срочности

# Творчество
export CREATIVE_TEMPERATURE=0.9           # высокая температура
export CREATIVE_PROBABILITY_BASE=0.5      # базовая вероятность (не порог)
export CREATIVE_SAVE_ALL=1                # сохранять все работы (не фильтровать)
```

## Риски

1. **LLM зависимость**: Многие компоненты требуют LLM (goals, symbols, synthesis)
   - **Митигация**: Fallback на rule-based для тестов

2. **Производительность**: Автономный loop может быть медленным
   - **Митигация**: Асинхронные операции, кэширование

3. **Стохастичность**: Вероятностные решения усложняют тестирование
   - **Митигация**: Seed для тестов, статистические метрики (тренды, не точные значения)

## Следующие шаги

1. **Неделя 1**: Начать с T-AUTONOMOUS-001 (Needs System)
2. **Код-ревью**: После каждой задачи
3. **Интеграционные тесты**: В конце каждой недели
4. **Detroit Test**: Финальная валидация в конце Iteration I

## Ключевые изменения от исходного плана

**Убрали жёсткие пороги**:
- ❌ `if curiosity > 0.7` → ✅ `if random() < curiosity * drive`
- ❌ `if needs['expression'] < 0.3` → ✅ `if random() < discomfort * 0.5`
- ❌ `if originality > 0.7: save()` → ✅ `save_all(importance=originality)`
- ❌ Detroit Test на 1 произведение → ✅ Detroit Test на тренд (10 образцов)

**Философия**: Естественное поведение = вероятностное, не детерминированное.

## Статус

🎯 **PLANNED** — готов к началу работы (естественная модель)
