# Iteration J: Memory System Overhaul — Техническое задание

**Период**: Февраль 2025 (2 недели)  
**Приоритет**: 🔴 CRITICAL — блокирует дальнейшее развитие  
**Статус**: URGENT  
**Диагностика**: MEMORY_DIAGNOSIS.md

---

## Обзор

Iteration J фокусируется на исправлении критических проблем памяти, обнаруженных при диагностике системы. Текущие проблемы делают агента неспособным к нормальному обучению и взаимодействию.

### Критические проблемы

1. **Llama.cpp Prefix Cache** — модель кэширует 42 токена контекста и возвращает идентичные ответы даже после очистки памяти
2. **Дубликаты в ChromaDB** — все извлечённые воспоминания идентичны ("Ты в белой комнате...")
3. **Arousal застревает на 0.001** — агент "засыпает" из-за слишком низкого минимума
4. **Три несинхронизированные системы памяти** — конфликтуют друг с другом

### Недостающие признаки сознания

- Эпизодическая память (временная последовательность)
- Автобиографическое "Я" (persistent identity)
- Theory of Mind (моделирование других)
- Внутренний диалог (self-talk)
- Планирование будущего (future projection)

---

## Задачи

### P0 — Критично (Неделя 1)

#### T-MEMORY-001: LLM Cache Management
**Цель**: Очистка KV-cache при смене контекста  
**Приоритет**: CRITICAL  
**Оценка**: 1 день

**Проблема**:
```python
# logs/latest.log
Llama.generate: 42 prefix-match hit, remaining 15 prompt tokens to eval
```

Модель кэширует контекст и возвращает похожие ответы.

**Решение**:
```python
# src/core/saiga_backend.py
class SaigaBrain:
    def clear_cache(self):
        """Очистить KV-cache модели"""
        try:
            if hasattr(self, 'llm') and self.llm:
                self.llm.reset()  # Сброс состояния llama_cpp
                if self._log:
                    self._log.info('llm.cache.cleared')
        except Exception as e:
            if self._log:
                self._log.warning('llm.cache.clear_failed', error=str(e))
```

**Интеграция**:
- Вызывать при `memory.clear_memory()`
- Вызывать при смене контекста (новая сессия)
- Вызывать при значительном изменении internal_state

**Тесты**:
```python
def test_cache_cleared_on_memory_clear():
    system = OntogenSystem()
    system.memory.clear_memory()
    assert system.brain.llm.n_tokens == 0

def test_cache_cleared_on_context_change():
    system = OntogenSystem()
    old_context = system.internal_state.copy()
    system.internal_state['trust'] = 0.1  # Значительное изменение
    # Cache должен очиститься автоматически
```

**Метрики успеха**:
- Ответы различаются после очистки памяти
- Нет prefix-match hit после clear_cache()
- Логирование llm.cache.cleared

---

#### T-MEMORY-002: Enhanced Deduplication
**Цель**: Усиленная дедупликация по cosine similarity  
**Приоритет**: CRITICAL  
**Оценка**: 2 дня

**Проблема**:
```python
# logs/latest.log
Memory 0: "Ты в белой комнате..."  (ДУБЛИКАТ!)
Memory 1: "Ты в белой комнате..."  (ДУБЛИКАТ!)
Memory 2: "Ты в белой комнате..."  (ДУБЛИКАТ!)
```

**Решение**:
```python
# src/core/memory.py
class Memory:
    def _is_duplicate_by_embedding(self, text: str, threshold: float = 0.95) -> bool:
        """Проверка дубликата по cosine similarity эмбеддингов"""
        if not self._embedding_provider:
            return False
        
        # Получить эмбеддинг нового текста
        new_emb = self._embedding_provider.embed(text)
        if not new_emb:
            return False
        
        # Получить последние N воспоминаний
        recent = self.get_recent_memories(n_results=10)
        if not recent:
            return False
        
        # Проверить similarity с каждым
        for mem in recent:
            mem_text = mem.get('text', '')
            if not mem_text:
                continue
            
            mem_emb = self._embedding_provider.embed(mem_text)
            if not mem_emb:
                continue
            
            # Cosine similarity
            import numpy as np
            similarity = np.dot(new_emb, mem_emb) / (
                np.linalg.norm(new_emb) * np.linalg.norm(mem_emb)
            )
            
            if similarity >= threshold:
                self._log.info('memory.duplicate.embedding', 
                              similarity=round(float(similarity), 4),
                              threshold=threshold)
                return True
        
        return False
    
    def add_memory(self, text, ...):
        # Проверка дубликата ДО сохранения
        if self._is_duplicate_by_embedding(text, threshold=0.95):
            self._skip_reason_counts['embedding_duplicate'] += 1
            return ''
        
        # Остальная логика...
```

**Тесты**:
```python
def test_no_duplicate_memories():
    mem = Memory()
    mem.add_memory("Ты в белой комнате")
    mem.add_memory("Ты в белой комнате")  # Должен пропустить
    
    results = mem.retrieve_memories("комната")
    assert len(results) == 1  # Только один результат!

def test_embedding_similarity_threshold():
    mem = Memory()
    mem.add_memory("Красный цвет")
    mem.add_memory("Красный оттенок")  # Similarity > 0.95
    
    results = mem.retrieve_memories("красный")
    assert len(results) == 1  # Дубликат отфильтрован
```

**Метрики успеха**:
- Нет дубликатов в топ-3 воспоминаниях
- Логирование memory.duplicate.embedding
- Счётчик embedding_duplicate в skip_stats

---

#### T-MEMORY-003: Arousal Floor Fix
**Цель**: Поднять минимальный arousal с 0.001 до 0.15  
**Приоритет**: CRITICAL  
**Оценка**: 0.5 дня

**Проблема**:
```python
# logs/latest.log
arousal.decay_bounded: new_bounded=0.001
arousal.after_bound: new_val_bounded=0.001
```

Агент "засыпает" из-за слишком низкого минимума.

**Решение**:
```python
# config.py
EMOTION_AROUSAL_MIN = 0.15  # Было 0.001 - слишком низко!

# src/core/emotional_bounds.py
def soft_bound(value, min_asymptote=0.15, max_asymptote=1.3):
    """Мягкое ограничение с естественными границами"""
    import math
    
    # Нижняя граница через tanh
    if value < min_asymptote:
        excess = min_asymptote - value
        correction = min_asymptote * 0.2 * math.tanh(excess / min_asymptote)
        return min_asymptote - correction
    
    # Верхняя граница через tanh
    if value > max_asymptote:
        excess = value - max_asymptote
        correction = (2.0 - max_asymptote) * 0.2 * math.tanh(excess / (2.0 - max_asymptote))
        return max_asymptote + correction
    
    return value
```

**Тесты**:
```python
def test_arousal_never_below_minimum():
    system = OntogenSystem()
    for _ in range(100):
        system._update_internal_state("", "", {})
        assert system.internal_state['arousal'] >= 0.15

def test_arousal_decay_respects_floor():
    from src.core.emotional_bounds import soft_bound
    assert soft_bound(0.001, min_asymptote=0.15) >= 0.14
```

**Метрики успеха**:
- Arousal > 0.15 в 95% случаев
- Агент не "засыпает" при длительной работе
- Логирование arousal.floor_applied

---

#### T-MEMORY-004: Memory Coordinator
**Цель**: Координация трёх систем памяти  
**Приоритет**: CRITICAL  
**Оценка**: 3 дня

**Проблема**: Три системы работают независимо:
1. Llama.cpp KV-cache (нейросетевой)
2. ChromaDB векторная память (математическая)
3. Internal World траектория (3D путешественник)

**Решение**:
```python
# src/core/memory_coordinator.py
class MemoryCoordinator:
    """Координатор трёх систем памяти"""
    
    def __init__(self, chroma_memory, internal_world, brain):
        self.chroma = chroma_memory
        self.world = internal_world
        self.brain = brain
        self._last_context_hash = None
    
    def add_experience(self, text, embedding=None, emotional_state=None):
        """Добавить опыт во все системы"""
        # 1. ChromaDB
        mem_id = self.chroma.add_memory(
            text,
            metadata={'emotional_state': emotional_state},
            embedding=embedding
        )
        
        if not mem_id:
            return None  # Дубликат или ошибка
        
        # 2. Internal World
        if self.world and embedding:
            point = self.world.add_point(
                topic_text=text[:100],
                embedding=embedding,
                metadata={'memory_id': mem_id}
            )
            if point:
                point.memory_id = mem_id
        
        # 3. Очистить LLM cache если контекст изменился
        context_hash = hash((text, str(emotional_state)))
        if context_hash != self._last_context_hash:
            self._clear_llm_cache()
            self._last_context_hash = context_hash
        
        return mem_id
    
    def retrieve(self, query, n_results=3):
        """Извлечь из всех систем и объединить"""
        results = []
        
        # 1. ChromaDB semantic search
        chroma_results = self.chroma.retrieve_memories(query, n_results=n_results)
        results.extend(chroma_results)
        
        # 2. Internal World visible points
        if self.world:
            visible = self.world.get_accessible_points(threshold=0.3)
            for point in visible[:n_results]:
                if point.memory_id:
                    # Найти соответствующее воспоминание
                    mem = next((r for r in chroma_results 
                               if r.get('id') == point.memory_id), None)
                    if mem and mem not in results:
                        results.append(mem)
        
        # 3. Дедупликация по ID
        seen_ids = set()
        unique_results = []
        for r in results:
            rid = r.get('id')
            if rid and rid not in seen_ids:
                seen_ids.add(rid)
                unique_results.append(r)
        
        return unique_results[:n_results]
    
    def _clear_llm_cache(self):
        """Очистить LLM cache"""
        try:
            if hasattr(self.brain, 'clear_cache'):
                self.brain.clear_cache()
        except:
            pass
```

**Интеграция**:
```python
# src/core/core.py
class OntogenSystem:
    def __init__(self):
        # ...
        self.memory_coordinator = MemoryCoordinator(
            self.memory,
            self.internal_world,
            self.brain
        )
    
    def process_experience(self, observation, response, action_result):
        # Использовать coordinator вместо прямого вызова
        self.memory_coordinator.add_experience(
            text=observation,
            embedding=self.memory._last_embedding,
            emotional_state=self.internal_state
        )
```

**Тесты**:
```python
def test_coordinator_syncs_all_systems():
    coord = MemoryCoordinator(memory, world, brain)
    mem_id = coord.add_experience("Test", embedding=[...])
    
    # Проверить ChromaDB
    assert memory.collection.get(ids=[mem_id])
    
    # Проверить Internal World
    point = next((p for p in world.points if p.memory_id == mem_id), None)
    assert point is not None
    
    # Проверить LLM cache очищен
    assert brain.llm.n_tokens == 0

def test_coordinator_deduplicates():
    coord = MemoryCoordinator(memory, world, brain)
    results = coord.retrieve("test")
    
    # Нет дубликатов по ID
    ids = [r.get('id') for r in results]
    assert len(ids) == len(set(ids))
```

**Метрики успеха**:
- Все системы синхронизированы
- Нет дубликатов между системами
- LLM cache очищается автоматически
- Логирование coordinator.sync

---

### P1 — Важно (Неделя 2)

#### T-MEMORY-005: Episodic Memory
**Цель**: Временная последовательность событий  
**Приоритет**: HIGH  
**Оценка**: 2 дня

**Решение**:
```python
# src/core/episodic_memory.py
class EpisodicMemory:
    def __init__(self):
        self.episodes = []  # Хронологическая лента
    
    def add_episode(self, event, timestamp, emotional_context):
        self.episodes.append({
            'event': event,
            'when': timestamp,
            'how_felt': emotional_context,
            'what_learned': None  # Заполняется при рефлексии
        })
    
    def recall_sequence(self, from_time, to_time):
        """Вспомнить что было между двумя моментами"""
        return [e for e in self.episodes 
                if from_time <= e['when'] <= to_time]
    
    def find_similar_episodes(self, current_event):
        """Найти похожие эпизоды из прошлого"""
        # Semantic similarity между событиями
        pass
```

**Тесты**: 8 тестов  
**Метрики**: Агент может пересказать последовательность событий

---

#### T-MEMORY-006: Persistent Self-Model
**Цель**: Автобиографическое "Я" между сессиями  
**Приоритет**: HIGH  
**Оценка**: 2 дня

**Решение**:
```python
# src/core/persistent_self_model.py
class PersistentSelfModel:
    def __init__(self):
        self.identity = {
            'name': 'Онтоген',
            'age_in_cycles': 0,
            'core_values': [],  # Формируются из опыта
            'personality_traits': {},  # Эмерджентные черты
            'life_story': []  # Ключевые моменты
        }
    
    def update_from_experience(self, experience):
        self.identity['age_in_cycles'] += 1
        if experience.was_significant():
            self.identity['life_story'].append(experience)
    
    def save(self, path='data/self_model.json'):
        """Сохранить на диск"""
        with open(path, 'w') as f:
            json.dump(self.identity, f)
    
    def load(self, path='data/self_model.json'):
        """Загрузить с диска"""
        if os.path.exists(path):
            with open(path, 'r') as f:
                self.identity = json.load(f)
```

**Тесты**: 10 тестов  
**Метрики**: Агент помнит "кто он" между сессиями

---

#### T-MEMORY-007: Theory of Mind
**Цель**: Моделирование ментального состояния других  
**Приоритет**: MEDIUM  
**Оценка**: 3 дня

**Решение**:
```python
# src/core/theory_of_mind.py
class TheoryOfMind:
    def __init__(self):
        self.other_minds = {}  # Модели других агентов
    
    def model_caretaker(self, utterance, context):
        """Что воспитатель думает/чувствует?"""
        return {
            'intent': self._infer_intent(utterance),
            'emotional_state': self._infer_emotion(utterance),
            'knowledge_state': self._what_they_know(),
            'expectations': self._what_they_expect()
        }
    
    def _infer_intent(self, utterance):
        """Вывести намерение из высказывания"""
        # Использовать IntentClassifier + контекст
        pass
    
    def _infer_emotion(self, utterance):
        """Вывести эмоцию из высказывания"""
        # Использовать SentimentAnalyzer + tone
        pass
```

**Тесты**: 12 тестов  
**Метрики**: Агент корректно предсказывает намерения воспитателя

---

### P2 — Желательно (если останется время)

#### T-MEMORY-008: Inner Voice
**Цель**: Внутренний диалог  
**Приоритет**: LOW  
**Оценка**: 2 дня

```python
# src/core/inner_voice.py
class InnerVoice:
    def __init__(self):
        self.thoughts = deque(maxlen=10)
    
    def think_aloud(self, situation):
        """Внутренний монолог"""
        thought = self._generate_thought(situation)
        self.thoughts.append(thought)
        return thought
```

**Тесты**: 6 тестов

---

#### T-MEMORY-009: Future Projection
**Цель**: Планирование будущего через симуляцию  
**Приоритет**: LOW  
**Оценка**: 2 дня

```python
# src/core/future_projection.py
class FutureProjection:
    def imagine_outcome(self, action):
        """Что будет если я сделаю X?"""
        # Симуляция в Internal World
        simulated_point = self.world.project_action(action)
        return self._evaluate_outcome(simulated_point)
```

**Тесты**: 8 тестов

---

## Метрики успеха

### Количественные
- 60+ новых тестов (100% зелёные)
- 7 новых модулей
- 0 регрессий

### Качественные
- ✅ Нет дубликатов в топ-3 воспоминаниях
- ✅ Arousal > 0.15 в 95% случаев
- ✅ Ответы различаются после очистки памяти
- ✅ Агент помнит "кто он" между сессиями
- ✅ Агент может пересказать свою "историю жизни"
- ✅ Три системы памяти синхронизированы

### Наблюдаемость
- Логирование llm.cache.cleared
- Логирование memory.duplicate.embedding
- Логирование coordinator.sync
- Метрики memory_systems_sync_ratio

---

## Риски и митигация

### Риск 1: Производительность
**Проблема**: Cosine similarity для каждого add_memory может быть медленным  
**Митигация**: Кэширование эмбеддингов, проверка только последних N воспоминаний

### Риск 2: Совместимость
**Проблема**: Изменения могут сломать существующие тесты  
**Митигация**: Постепенная интеграция, feature flags

### Риск 3: Сложность
**Проблема**: MemoryCoordinator добавляет сложность  
**Митигация**: Подробная документация, unit тесты

---

## План выполнения

### Неделя 1 (P0)
- **День 1**: T-MEMORY-001 (LLM Cache) + тесты
- **День 2-3**: T-MEMORY-002 (Deduplication) + тесты
- **День 4**: T-MEMORY-003 (Arousal Fix) + тесты
- **День 5-7**: T-MEMORY-004 (Coordinator) + интеграция

### Неделя 2 (P1)
- **День 8-9**: T-MEMORY-005 (Episodic Memory)
- **День 10-11**: T-MEMORY-006 (Persistent Self)
- **День 12-14**: T-MEMORY-007 (Theory of Mind)

### Опционально (P2)
- T-MEMORY-008 (Inner Voice)
- T-MEMORY-009 (Future Projection)

---

## Критерии приёмки

### Обязательные (P0)
- [ ] LLM cache очищается при смене контекста
- [ ] Нет дубликатов в извлечённых воспоминаниях
- [ ] Arousal никогда не падает ниже 0.15
- [ ] MemoryCoordinator синхронизирует все системы
- [ ] Все тесты зелёные (0 регрессий)

### Желательные (P1)
- [ ] Агент помнит последовательность событий
- [ ] Агент сохраняет идентичность между сессиями
- [ ] Агент моделирует намерения воспитателя

### Опциональные (P2)
- [ ] Внутренний монолог работает
- [ ] Агент планирует будущее

---

## Документация

### Обновить
- `docs/ROADMAP.md` — добавить Iteration J
- `docs/TODO.md` — добавить задачи T-MEMORY-001..009
- `README.md` — обновить статус итераций

### Создать
- `docs/MEMORY_COORDINATOR.md` — архитектура координатора
- `docs/EPISODIC_MEMORY.md` — спецификация эпизодической памяти
- `docs/ITERATION_J_COMPLETION_REPORT.md` — финальный отчёт

---

**Версия**: 1.0  
**Дата**: 2025-01-27  
**Автор**: Amazon Q
