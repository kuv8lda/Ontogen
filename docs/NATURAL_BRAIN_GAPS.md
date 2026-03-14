# Ontogen: Gaps in Natural Brain Modeling

**Дата**: 2025-01-26  
**Статус**: CRITICAL ANALYSIS  
**Цель**: Выявление искусственных ограничений, препятствующих естественному моделированию мозга

---

## 🔴 Критические искусственные ограничения

### 1. Жёсткое клампирование эмоций [0,1]

**Проблема**: `_clamp_internal_state()` принудительно ограничивает все эмоциональные состояния диапазоном [0,1].

**Почему неестественно**:
- Человеческие эмоции не имеют жёстких границ
- Экстремальные состояния (паника, эйфория, ярость) выходят за "нормальные" пределы
- Клампирование подавляет естественную динамику и делает систему "плоской"

**Противоречие в коде**:
- `_apply_dynamics()` пытается использовать мягкое сжатие для [-0.5, 1.5]
- `_clamp_internal_state()` затем жёстко обрезает всё до [0,1]
- Результат: естественность уничтожается

**Решение**:
```python
# ВМЕСТО жёсткого clamp:
clamped = max(0.0, min(1.0, v))

# ИСПОЛЬЗОВАТЬ мягкое сжатие с расширенным диапазоном:
def soft_bound(v, center=0.5, scale=0.5, steepness=2.0):
    """Мягкое ограничение через сигмоиду с расширенным диапазоном"""
    normalized = (v - center) / scale
    return center + scale * np.tanh(normalized / steepness)

# Диапазон: примерно [-0.3, 1.3] с мягкими границами
# Экстремальные значения возможны, но требуют сильных стимулов
```

**Приоритет**: CRITICAL  
**Задача**: T-NATURAL-001

---

### 2. Константный порог новизны для запоминания

**Проблема**: `MEMORY_STORE_MIN_NOVELTY = 0.02` — фиксированный порог.

**Почему неестественно**:
- Человек запоминает даже малозначимые детали в эмоционально насыщенных ситуациях
- При высоком arousal/valence порог должен снижаться
- При низком trust/curiosity порог должен повышаться
- Текущая реализация блокирует запоминание важных повторяющихся паттернов

**Решение**:
```python
def adaptive_novelty_threshold(base_threshold, emotional_state):
    """Адаптивный порог новизны на основе эмоционального состояния"""
    arousal = emotional_state.get('arousal', 0.3)
    valence = emotional_state.get('valence', 0.5)
    trust = emotional_state.get('trust', 0.5)
    
    # Высокое возбуждение → ниже порог (запоминаем больше)
    arousal_factor = 1.0 - (arousal * 0.5)
    
    # Позитивная валентность → ниже порог
    valence_factor = 1.0 - ((valence - 0.5) * 0.3)
    
    # Низкое доверие → выше порог (фильтруем)
    trust_factor = 0.5 + (trust * 0.5)
    
    return base_threshold * arousal_factor * valence_factor * trust_factor
```

**Приоритет**: HIGH  
**Задача**: T-NATURAL-002

---

### 3. Отсутствие естественного забывания

**Проблема**: Воспоминания в ChromaDB хранятся вечно без decay.

**Почему неестественно**:
- Человеческий мозг забывает неиспользуемую информацию
- Воспоминания "выцветают" без повторного доступа
- Важные воспоминания консолидируются, неважные — исчезают

**Текущее состояние**:
- ✅ Internal World имеет decay для accessibility
- ❌ Основная память (ChromaDB) не имеет decay
- ❌ Нет механизма "выцветания" неиспользуемых воспоминаний

**Решение**:
```python
class MemoryDecay:
    """Естественное забывание воспоминаний"""
    
    def __init__(self):
        self.access_counts = {}  # id -> count
        self.last_access = {}    # id -> timestamp
        self.importance_boost = {}  # id -> boost factor
    
    def record_access(self, memory_id):
        """Запись доступа к воспоминанию"""
        self.access_counts[memory_id] = self.access_counts.get(memory_id, 0) + 1
        self.last_access[memory_id] = time.time()
    
    def calculate_retention(self, memory_id, base_importance):
        """Вычисление вероятности сохранения воспоминания"""
        now = time.time()
        last_access_time = self.last_access.get(memory_id, now)
        time_since_access = now - last_access_time
        
        # Кривая забывания Эббингауза
        decay_factor = np.exp(-time_since_access / (86400 * 7))  # 7 дней half-life
        
        # Частота доступа повышает retention
        access_boost = np.log1p(self.access_counts.get(memory_id, 0)) * 0.1
        
        # Важность воспоминания
        importance = base_importance + self.importance_boost.get(memory_id, 0.0)
        
        return decay_factor * (1.0 + access_boost) * importance
    
    def should_forget(self, memory_id, base_importance, threshold=0.1):
        """Решение о забывании воспоминания"""
        retention = self.calculate_retention(memory_id, base_importance)
        return retention < threshold
```

**Приоритет**: HIGH  
**Задача**: T-NATURAL-003

---

### 4. Отсутствие "сна" и консолидации памяти

**Проблема**: Нет периода "отключения" для реорганизации памяти.

**Почему неестественно**:
- Человеческий мозг консолидирует память во время сна
- Важные воспоминания переносятся из краткосрочной в долгосрочную память
- Происходит реорганизация и связывание воспоминаний
- Эмоциональная "перезагрузка"

**Текущее состояние**:
- `_reflect_on_experience()` вызывается каждые 5 циклов
- Это НЕ аналог сна: нет отключения от внешних стимулов
- Нет переноса краткосрочной памяти в долгосрочную

**Решение**:
```python
class SleepCycle:
    """Моделирование сна и консолидации памяти"""
    
    def __init__(self, sleep_every_n_cycles=100):
        self.sleep_every = sleep_every_n_cycles
        self.cycles_since_sleep = 0
    
    def should_sleep(self, internal_state):
        """Решение о необходимости сна"""
        self.cycles_since_sleep += 1
        
        # Принудительный сон каждые N циклов
        if self.cycles_since_sleep >= self.sleep_every:
            return True
        
        # Ранний сон при истощении
        arousal = internal_state.get('arousal', 0.3)
        curiosity = internal_state.get('curiosity', 0.5)
        
        if arousal < 0.15 and curiosity < 0.2:
            return True
        
        return False
    
    def consolidate_memory(self, memory, internal_state):
        """Консолидация памяти во время сна"""
        # 1. Перенос важных краткосрочных воспоминаний в долгосрочные
        short_term = memory.get_recent_memories(50)
        
        for mem in short_term:
            importance = self._calculate_importance(mem, internal_state)
            if importance > 0.7:
                memory.mark_as_consolidated(mem['id'])
        
        # 2. Связывание похожих воспоминаний
        clusters = memory.cluster_memories(n_clusters=10)
        for cluster in clusters:
            memory.create_associations(cluster)
        
        # 3. Забывание неважных воспоминаний
        all_memories = memory.get_all_memories()
        for mem in all_memories:
            if memory.should_forget(mem['id']):
                memory.soft_delete(mem['id'])  # Не удаляем, а помечаем
        
        # 4. Эмоциональная "перезагрузка"
        internal_state['arousal'] = 0.3
        internal_state['curiosity'] = 0.5
        internal_state['mood'] = (internal_state['mood'] + 0.5) / 2  # Регрессия к среднему
        
        self.cycles_since_sleep = 0
```

**Приоритет**: MEDIUM  
**Задача**: T-NATURAL-004

---

### 5. Отсутствие "внимания" и фокуса

**Проблема**: Система обрабатывает все воспоминания равномерно.

**Почему неестественно**:
- Человеческое внимание ограничено (7±2 объекта)
- Фокус внимания динамически смещается
- Нерелевантная информация игнорируется

**Текущее состояние**:
- `retrieve_memories(n_results=3)` — фиксированное число
- Нет механизма "игнорирования" нерелевантных воспоминаний
- Нет динамического расширения/сужения фокуса

**Решение**:
```python
class AttentionManager:
    """Управление фокусом внимания"""
    
    def __init__(self, base_capacity=5):
        self.base_capacity = base_capacity
        self.current_focus = []
        self.ignored_topics = set()
    
    def calculate_attention_capacity(self, internal_state):
        """Динамическая ёмкость внимания"""
        arousal = internal_state.get('arousal', 0.3)
        curiosity = internal_state.get('curiosity', 0.5)
        
        # Высокое возбуждение → узкий фокус
        # Низкое возбуждение → широкий фокус
        capacity = self.base_capacity * (1.0 + (0.5 - arousal) * 0.5)
        
        # Высокое любопытство → расширение фокуса
        capacity *= (1.0 + curiosity * 0.3)
        
        return int(np.clip(capacity, 2, 10))
    
    def filter_memories(self, memories, query, internal_state):
        """Фильтрация воспоминаний через призму внимания"""
        capacity = self.calculate_attention_capacity(internal_state)
        
        # Удаляем игнорируемые темы
        filtered = [m for m in memories if not self._is_ignored(m)]
        
        # Сортируем по релевантности + эмоциональной значимости
        scored = [(m, self._attention_score(m, query, internal_state)) 
                  for m in filtered]
        scored.sort(key=lambda x: x[1], reverse=True)
        
        return [m for m, score in scored[:capacity]]
    
    def _attention_score(self, memory, query, internal_state):
        """Оценка привлечения внимания"""
        # Базовая релевантность (cosine similarity)
        relevance = memory.get('relevance', 0.5)
        
        # Эмоциональная значимость
        emotional_weight = abs(memory.get('valence', 0.5) - 0.5) * 2
        
        # Новизна
        novelty = memory.get('novelty', 0.5)
        
        # Текущее эмоциональное состояние влияет на вес
        arousal = internal_state.get('arousal', 0.3)
        
        return relevance * (1.0 + emotional_weight * arousal + novelty * 0.3)
```

**Приоритет**: MEDIUM  
**Задача**: T-NATURAL-005

---

## 🟡 Менее критичные ограничения

### 6. Отсутствие "предвосхищения"

Человеческий мозг постоянно генерирует предсказания о будущем. Ontogen реагирует только на текущие стимулы.

**Решение**: Добавить `PredictionEngine` для генерации ожиданий.

**Приоритет**: LOW  
**Задача**: T-NATURAL-006

---

### 7. Отсутствие "контекстной модуляции"

Одно и то же воспоминание должно интерпретироваться по-разному в зависимости от контекста.

**Решение**: Добавить `ContextModulator` для динамической переоценки воспоминаний.

**Приоритет**: LOW  
**Задача**: T-NATURAL-007

---

## ✅ Что сделано правильно

1. **Multilayer decay** (fast/slow) — хорошая аппроксимация разных временных масштабов
2. **Internal World с decay** — моделирует "зарастание" неиспользуемых путей
3. **Semantic clustering** — естественная группировка воспоминаний
4. **Creative impulse** — спонтанная генерация (аналог инсайтов)
5. **Adaptive thresholds** — динамическая подстройка порогов
6. **Semantic window** — динамическое окно видимости

---

## 📊 Приоритизация задач

| Задача | Приоритет | Сложность | Влияние на естественность |
|--------|-----------|-----------|---------------------------|
| T-NATURAL-001 | CRITICAL | LOW | ⭐⭐⭐⭐⭐ |
| T-NATURAL-002 | HIGH | MEDIUM | ⭐⭐⭐⭐ |
| T-NATURAL-003 | HIGH | HIGH | ⭐⭐⭐⭐ |
| T-NATURAL-004 | MEDIUM | HIGH | ⭐⭐⭐ |
| T-NATURAL-005 | MEDIUM | MEDIUM | ⭐⭐⭐ |
| T-NATURAL-006 | LOW | MEDIUM | ⭐⭐ |
| T-NATURAL-007 | LOW | LOW | ⭐⭐ |

---

## 🎯 Рекомендуемый порядок реализации

### Iteration H: Natural Brain Modeling

**Фаза 1: Устранение жёстких ограничений** (1-2 недели)
1. T-NATURAL-001: Мягкое ограничение эмоций
2. T-NATURAL-002: Адаптивный порог новизны

**Фаза 2: Естественное забывание** (2-3 недели)
3. T-NATURAL-003: Memory decay система
4. T-NATURAL-004: Sleep cycle и консолидация

**Фаза 3: Внимание и контекст** (2-3 недели)
5. T-NATURAL-005: Attention manager
6. T-NATURAL-006: Prediction engine
7. T-NATURAL-007: Context modulator

**Ожидаемый результат**: Система, максимально приближенная к естественной работе человеческого мозга, без искусственных ограничений.

---

**Дата**: 2025-01-26  
**Версия**: 1.0  
**Статус**: READY FOR IMPLEMENTATION
