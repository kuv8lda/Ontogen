# Iteration J: Emergency Action Plan

**Дата**: 2025-12-01  
**Статус**: 🔴 EMERGENCY — система нефункциональна  
**Срок**: 4 дня (P0 задачи)  
**Цель**: Восстановить базовую функциональность памяти

---

## Ситуация

Система памяти Ontogen находится в критическом состоянии:
- ❌ Агент генерирует идентичные ответы (LLM cache pollution)
- ❌ Surprise = 0 (нет logprobs)
- ❌ Память не передаётся в LLM (намеренно отключена)
- ❌ Arousal = 0.001 (агент "засыпает")
- ❌ Три системы памяти конфликтуют

**Без исправления P0 проблем дальнейшее развитие НЕВОЗМОЖНО.**

---

## P0 Задачи (4 дня)

### День 1: Surprise System + Memory Context

#### Утро (4 часа): T-MEMORY-002 Surprise System Fix

**Файл**: `src/core/saiga_backend.py` (строка ~455)

**Текущий код**:
```python
gen_kwargs = {
    'top_k': params.get('top_k', 40),
    'top_p': params.get('top_p', 0.95),
    'temperature': params.get('temperature', 0.3),
    'repeat_penalty': params.get('repeat_penalty', 1.1),
    'max_tokens': max(64, int(params.get('max_new_tokens', 64))),
    'stream': False,
    # ❌ ОТСУТСТВУЕТ: 'logprobs': True
}
```

**Исправление**:
```python
gen_kwargs = {
    'top_k': params.get('top_k', 40),
    'top_p': params.get('top_p', 0.95),
    'temperature': params.get('temperature', 0.3),
    'repeat_penalty': params.get('repeat_penalty', 1.1),
    'max_tokens': max(64, int(params.get('max_new_tokens', 64))),
    'stream': False,
    'logprobs': True,  # ✅ ДОБАВИТЬ ЭТУ СТРОКУ
}
```

**Тесты**:
```python
# tests/test_surprise_fix.py
def test_logprobs_returned():
    brain = SaigaBrain(...)
    response = brain.think("Test", "")
    assert brain.last_surprise is not None
    assert brain.last_surprise_source == "llama_cpp"
    assert brain.last_surprise > 0

def test_prediction_error_computed():
    system = OntogenSystem()
    system._update_internal_state("Test", "Response", {})
    assert system._last_surprise is not None
    assert system._compute_prediction_error() > 0

def test_curiosity_affected_by_surprise():
    system = OntogenSystem()
    before_curiosity = system.internal_state['curiosity']
    # Simulate high surprise
    system._last_surprise = 15.0
    system._apply_dynamics(0.5, 0.0, {})
    after_curiosity = system.internal_state['curiosity']
    assert after_curiosity > before_curiosity
```

**Проверка**:
```bash
python -m pytest tests/test_surprise_fix.py -v
```

**Ожидаемый результат**:
- `surprise_source: "llama_cpp"`
- `token_count: 44` (реальное количество)
- `prediction_error` работает → влияет на curiosity

---

#### День (4 часа): T-MEMORY-003 Re-enable Memory Context

**Файл**: `src/core/saiga_backend.py` (строка ~420)

**Текущий код**:
```python
def _create_prompt(self, observation: str, memory_context: str = '', ...):
    parts = []
    # ВРЕМЕННО ОТКЛЮЧАЕМ ПАМЯТЬ ДЛЯ ДИАГНОСТИКИ
    if observation and observation.strip():
        parts.append(observation.strip())
    # ПАМЯТЬ ОТКЛЮЧЕНА
    # if memory_context and memory_context.strip():
    #     parts.append("(Прошлый опыт: " + memory_context.strip() + ")")
    prompt = "\\n\\n".join(parts) if parts else observation or ""
    return prompt
```

**Исправление**:
```python
def _create_prompt(self, observation: str, memory_context: str = '', ...):
    parts = []
    if observation and observation.strip():
        parts.append(observation.strip())
    # ✅ ВКЛЮЧИТЬ ОБРАТНО
    if memory_context and memory_context.strip():
        parts.append("(Прошлый опыт: " + memory_context.strip() + ")")
    prompt = "\\n\\n".join(parts) if parts else observation or ""
    
    # DEBUG: Log prompt structure
    if self._log:
        self._log.debug('saiga.prompt_structure', 
                       obs_len=len(observation or ''),
                       mem_len=len(memory_context or ''),
                       total_len=len(prompt),
                       obs_first=bool(observation and observation.strip()),
                       mem_second=bool(memory_context and memory_context.strip()))
    return prompt
```

**Тесты**:
```python
# tests/test_memory_context.py
def test_memory_context_passed_to_llm():
    brain = SaigaBrain(...)
    prompt = brain._create_prompt("Observation", "Memory context")
    assert "Memory context" in prompt
    assert "Прошлый опыт" in prompt

def test_memory_context_in_logs():
    brain = SaigaBrain(...)
    brain.think("Observation", "Memory context")
    # Check logs for mem_len > 0
    assert brain._log.last_debug['mem_len'] > 0

def test_different_responses_with_different_memory():
    brain = SaigaBrain(...)
    response1 = brain.think("Test", "Memory A")
    brain.clear_cache()
    response2 = brain.think("Test", "Memory B")
    assert response1 != response2  # Должны различаться
```

**Проверка**:
```bash
python -m pytest tests/test_memory_context.py -v
```

**Ожидаемый результат**:
- `mem_len > 0` в логах
- Агент помнит прошлые разговоры
- Ответы различаются при разной памяти

---

### День 2: Cache Management + Arousal Fix

#### Утро (4 часа): T-MEMORY-001 LLM Cache Management

**Файл**: `src/core/saiga_backend.py` (метод `think`)

**Текущий код**:
```python
def think(self, observation, memory_context, ...):
    # T-MEMORY-001: Clear cache when context changes significantly
    try:
        context_str = f"{observation[:200]}|{memory_context[:200]}"
        context_hash = hash(context_str)
        if self._last_context_hash is not None and context_hash != self._last_context_hash:
            # Context changed - clear cache to prevent identical responses
            self.clear_cache()  # ✅ Метод существует
        self._last_context_hash = context_hash
    except Exception as e:
        if self._log:
            self._log.warning('saiga.context_hash_failed', error=str(e))
```

**Проблема**: Метод `clear_cache()` существует, но НЕ ВЫЗЫВАЕТСЯ при смене контекста.

**Исправление**: Убедиться, что вызов происходит:

```python
def think(self, observation, memory_context, ...):
    # КРИТИЧНО: Очистка cache при смене контекста
    context_str = f"{observation[:200]}|{memory_context[:200]}"
    context_hash = hash(context_str)
    
    if self._last_context_hash is not None and context_hash != self._last_context_hash:
        # Context changed - clear cache
        self.clear_cache()
        if self._log:
            self._log.info('saiga.cache_cleared', reason='context_changed')
    
    self._last_context_hash = context_hash
    
    # ... rest of think() ...
```

**Тесты**:
```python
# tests/test_cache_management.py
def test_cache_cleared_on_context_change():
    brain = SaigaBrain(...)
    response1 = brain.think("Context A", "")
    response2 = brain.think("Context B", "")  # Должен очистить cache
    assert response1 != response2

def test_cache_not_cleared_on_same_context():
    brain = SaigaBrain(...)
    response1 = brain.think("Same", "")
    response2 = brain.think("Same", "")  # Cache НЕ очищается
    # Может быть идентичным (это OK)

def test_cache_cleared_logged():
    brain = SaigaBrain(...)
    brain.think("A", "")
    brain.think("B", "")
    # Check logs for 'saiga.cache_cleared'
    assert 'cache_cleared' in brain._log.events
```

**Проверка**:
```bash
python -m pytest tests/test_cache_management.py -v
```

**Ожидаемый результат**:
- Разные ответы на разные контексты
- Логирование очистки cache

---

#### День (4 часа): T-MEMORY-004 Arousal Floor Fix

**Файлы**: 
- `config.py`
- `src/core/emotional_bounds.py`

**Текущий код** (config.py):
```python
EMOTION_AROUSAL_MIN = 0.001  # ❌ СЛИШКОМ НИЗКО
EMOTION_DECAY_FAST = 0.95    # ❌ СЛИШКОМ АГРЕССИВНО
```

**Исправление** (config.py):
```python
EMOTION_AROUSAL_MIN = 0.15  # ✅ Поднять минимум
EMOTION_DECAY_FAST = 0.98   # ✅ Медленнее decay
```

**Текущий код** (emotional_bounds.py):
```python
def soft_bound(v, min_asymptote=0.001, max_asymptote=0.85):
    # ❌ min_asymptote слишком низкий
    pass
```

**Исправление** (emotional_bounds.py):
```python
def soft_bound(v, min_asymptote=0.15, max_asymptote=0.85):
    """Мягкое ограничение через tanh.
    
    Args:
        v: Значение для ограничения
        min_asymptote: Минимальная асимптота (default: 0.15)
        max_asymptote: Максимальная асимптота (default: 0.85)
    
    Returns:
        Ограниченное значение
    """
    import math
    
    # Если значение в пределах [min_asymptote, max_asymptote], возвращаем как есть
    if min_asymptote <= v <= max_asymptote:
        return v
    
    # Если ниже минимума
    if v < min_asymptote:
        deficit = min_asymptote - v
        correction = (min_asymptote - 0.0) * math.tanh(deficit / (min_asymptote - 0.0 + 0.01))
        return min_asymptote - correction
    
    # Если выше максимума
    if v > max_asymptote:
        excess = v - max_asymptote
        correction = (1.0 - max_asymptote) * math.tanh(excess / (1.0 - max_asymptote + 0.01))
        return max_asymptote + correction
    
    return v
```

**Тесты**:
```python
# tests/test_arousal_floor.py
def test_arousal_never_below_015():
    system = OntogenSystem()
    # Simulate 100 steps with decay
    for _ in range(100):
        system._update_internal_state("Test", "Response", {})
    assert system.internal_state['arousal'] >= 0.15

def test_arousal_recovers_from_low():
    system = OntogenSystem()
    system.internal_state['arousal'] = 0.10  # Ниже минимума
    system._update_internal_state("Exciting event!", "Wow!", {})
    assert system.internal_state['arousal'] >= 0.15

def test_soft_bound_respects_floor():
    from src.core.emotional_bounds import soft_bound
    assert soft_bound(0.001) >= 0.15
    assert soft_bound(0.10) >= 0.15
    assert soft_bound(0.20) == 0.20  # В пределах нормы
```

**Проверка**:
```bash
python -m pytest tests/test_arousal_floor.py -v
```

**Ожидаемый результат**:
- Arousal >= 0.15 в 100% случаев
- Агент не "засыпает"
- Эмоциональная реактивность восстановлена

---

### День 3-4: Memory Coordinator

#### T-MEMORY-005 Memory Coordinator (2 дня)

**Файл**: `src/core/memory_coordinator.py` (новый)

**Создать новый модуль**:

```python
"""Memory Coordinator - координация трёх систем памяти.

Координирует:
1. LLM KV-Cache (llama.cpp)
2. ChromaDB (векторная БД)
3. Internal World (3D карта)
"""

import logging
from typing import Optional, List, Dict, Any
import numpy as np

logger = logging.getLogger('ontogen.memory_coordinator')


class MemoryCoordinator:
    """Координатор трёх систем памяти."""
    
    def __init__(self, chroma_db, internal_world, llm_brain):
        """Инициализация координатора.
        
        Args:
            chroma_db: ChromaDB memory instance
            internal_world: TrajectoryTracker instance
            llm_brain: SaigaBrain instance
        """
        self.chroma = chroma_db
        self.world = internal_world
        self.llm = llm_brain
        self._duplicate_threshold = 0.95
        
    def add_experience(self, text: str, embedding: np.ndarray, 
                      emotional_state: Dict[str, float]) -> Optional[str]:
        """Добавить опыт во все системы памяти.
        
        Args:
            text: Текст воспоминания
            embedding: Векторное представление
            emotional_state: Эмоциональное состояние
        
        Returns:
            memory_id если добавлено, None если дубликат
        """
        # 1. Проверить дубликаты (cosine similarity)
        if self._is_duplicate(embedding):
            logger.debug('memory_coordinator.duplicate_skipped')
            return None
        
        # 2. Добавить в ChromaDB
        memory_id = self.chroma.add_memory(text, metadata={
            'type': 'experience',
            'emotional_state': emotional_state
        })
        
        # 3. Добавить точку в Internal World
        if self.world:
            point = self.world.add_point(
                topic_text=text[:100],
                embedding=embedding,
                metadata={
                    'emotional_state': emotional_state,
                    'memory_id': memory_id
                }
            )
            if point:
                point.memory_id = memory_id
        
        # 4. Очистить LLM cache (контекст изменился)
        if self.llm:
            self.llm.clear_cache()
            logger.debug('memory_coordinator.cache_cleared', memory_id=memory_id)
        
        return memory_id
    
    def retrieve_context(self, query: str, query_embedding: np.ndarray, 
                        n_results: int = 3) -> str:
        """Извлечь контекст из всех систем памяти.
        
        Args:
            query: Текст запроса
            query_embedding: Векторное представление запроса
            n_results: Количество результатов
        
        Returns:
            Форматированный контекст для LLM
        """
        # 1. Извлечь из ChromaDB
        chroma_memories = self.chroma.retrieve_memories(query, n_results)
        
        # 2. Найти соседние точки в Internal World
        world_points = []
        if self.world:
            world_points = self.world.find_nearby(query_embedding, k=5)
        
        # 3. Объединить и дедуплицировать
        combined = self._merge_and_deduplicate(chroma_memories, world_points)
        
        # 4. Форматировать для LLM
        return self._format_context(combined)
    
    def _is_duplicate(self, embedding: np.ndarray) -> bool:
        """Проверить, является ли embedding дубликатом.
        
        Args:
            embedding: Векторное представление
        
        Returns:
            True если дубликат
        """
        # Получить последние N embeddings из ChromaDB
        recent = self.chroma.get_recent_embeddings(n=50)
        
        for emb in recent:
            similarity = self._cosine_similarity(embedding, emb)
            if similarity > self._duplicate_threshold:
                return True
        
        return False
    
    def _cosine_similarity(self, a: np.ndarray, b: np.ndarray) -> float:
        """Вычислить cosine similarity между двумя векторами."""
        return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))
    
    def _merge_and_deduplicate(self, chroma_memories: List[Dict], 
                               world_points: List[Any]) -> List[Dict]:
        """Объединить и дедуплицировать воспоминания."""
        seen_ids = set()
        merged = []
        
        # Добавить из ChromaDB
        for mem in chroma_memories:
            mem_id = mem.get('id')
            if mem_id and mem_id not in seen_ids:
                seen_ids.add(mem_id)
                merged.append(mem)
        
        # Добавить из Internal World
        for point in world_points:
            mem_id = getattr(point, 'memory_id', None)
            if mem_id and mem_id not in seen_ids:
                seen_ids.add(mem_id)
                merged.append({
                    'id': mem_id,
                    'text': point.topic_text,
                    'metadata': point.metadata
                })
        
        return merged[:3]  # Топ-3
    
    def _format_context(self, memories: List[Dict]) -> str:
        """Форматировать контекст для LLM."""
        if not memories:
            return ""
        
        parts = []
        for mem in memories:
            text = mem.get('text', '')
            if text:
                # Обрезать до 100 символов
                preview = text[:100] + ("..." if len(text) > 100 else "")
                parts.append(preview)
        
        return "\\n".join(parts)
```

**Интеграция в OntogenSystem** (`src/core/core.py`):

```python
class OntogenSystem:
    def __init__(self):
        # ... existing init ...
        
        # Memory Coordinator (T-MEMORY-005)
        try:
            from .memory_coordinator import MemoryCoordinator
            self.memory_coordinator = MemoryCoordinator(
                chroma_db=self.memory,
                internal_world=self.internal_world,
                llm_brain=self.brain
            )
        except Exception:
            self.memory_coordinator = None
    
    def process_experience(self, observation, response, action_result=None):
        # ... existing code ...
        
        # Использовать координатор вместо прямого вызова memory.add_memory
        if self.memory_coordinator:
            embedding = self.memory._last_embedding
            emotional_state = {
                'arousal': self.internal_state.get('arousal', 0.3),
                'valence': self.internal_state.get('valence', 0.5),
                'trust': self.internal_state.get('trust', 0.5)
            }
            self.memory_coordinator.add_experience(
                text=response,
                embedding=embedding,
                emotional_state=emotional_state
            )
```

**Тесты**:
```python
# tests/test_memory_coordinator.py
def test_coordinator_adds_to_all_systems():
    coordinator = MemoryCoordinator(chroma, world, llm)
    memory_id = coordinator.add_experience("Test", embedding, {})
    
    # Проверить ChromaDB
    assert chroma.get_memory(memory_id) is not None
    
    # Проверить Internal World
    point = world.get_point_by_memory_id(memory_id)
    assert point is not None
    
    # Проверить LLM cache cleared
    assert llm.cache_cleared

def test_coordinator_skips_duplicates():
    coordinator = MemoryCoordinator(chroma, world, llm)
    id1 = coordinator.add_experience("Test", embedding, {})
    id2 = coordinator.add_experience("Test", embedding, {})  # Дубликат
    assert id2 is None

def test_coordinator_retrieves_from_all_systems():
    coordinator = MemoryCoordinator(chroma, world, llm)
    context = coordinator.retrieve_context("Query", query_embedding)
    assert len(context) > 0
    # Должен содержать воспоминания из обеих систем
```

**Проверка**:
```bash
python -m pytest tests/test_memory_coordinator.py -v
```

**Ожидаемый результат**:
- Три системы синхронизированы
- Нет дубликатов
- Контекст извлекается из всех источников

---

## Проверка результатов

После завершения P0 задач запустить полную диагностику:

```bash
# 1. Запустить все тесты
python -m pytest tests/ -v

# 2. Запустить агента
python run_ontogen.py

# 3. Проверить метрики в логах
tail -f logs/latest.log | grep -E "(surprise|arousal|mem_len|novelty)"
```

**Ожидаемые метрики**:

| Метрика | Было | Должно быть | Статус |
|---------|------|-------------|--------|
| Arousal | 0.001 | 0.15-0.7 | ✅ |
| Surprise | "" | 5-15 | ✅ |
| Memory Context | 0 chars | 100-300 | ✅ |
| Novelty | 0.03 | 0.3-0.7 | 🟡 (P1) |
| Curiosity | 0.56 | 0.5-0.8 | ✅ |

---

## Следующие шаги (P1)

После завершения P0 переходить к P1 задачам:

1. **T-MEMORY-006**: Enhanced Deduplication (1 день)
2. **T-MEMORY-007**: Episodic Memory (2 дня)
3. **T-MEMORY-008**: Persistent Self-Model (2 дня)

**Итого P1**: 5 дней

---

## Критерии успеха

### P0 (День 4)

- ✅ Агент генерирует разные ответы на разные контексты
- ✅ Surprise работает, влияет на curiosity
- ✅ Память передаётся в LLM
- ✅ Arousal >= 0.15 в 95% случаев
- ✅ Три системы координированы
- ✅ Нет дубликатов в топ-3 воспоминаниях

### Метрики

- **Arousal**: >= 0.15 (было 0.001)
- **Surprise**: 5-15 (было "")
- **Memory Context**: 100-300 chars (было 0)
- **Prediction Error**: > 0 (было 0)
- **Curiosity Growth**: > 0 при surprise (было 0)

---

**Автор**: Amazon Q  
**Дата**: 2025-12-01  
**Версия**: 1.0
