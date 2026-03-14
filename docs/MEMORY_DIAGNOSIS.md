# Memory System Diagnosis Report

**Дата**: 2025-12-01  
**Статус**: 🔴 CRITICAL — система памяти нефункциональна  
**Приоритет**: P0 — блокирует все функции сознания

---

## Executive Summary

Система памяти Ontogen находится в критическом состоянии. Три независимые системы памяти конфликтуют, агент генерирует идентичные ответы даже после очистки памяти, эмоциональное состояние застревает на минимуме. **Агент не может учиться, не может помнить, не может реагировать.**

---

## Критические проблемы

### 1. LLM KV-Cache Pollution (CRITICAL)

**Симптомы**:
```
"graphs reused = 42"
"Llama.generate: 41 prefix-match hit"
```

**Проблема**: llama.cpp кэширует 42 токена промпта, возвращает идентичные ответы независимо от контекста.

**Корневая причина**: Отсутствует очистка KV-cache при смене контекста.

**Решение**:
```python
class SaigaBrain:
    def clear_cache(self):
        if self.model and hasattr(self.model, 'reset'):
            self.model.reset()
    
    def think(self, observation, memory_context, ...):
        context_hash = hash(f"{observation[:200]}|{memory_context[:200]}")
        if self._last_context_hash != context_hash:
            self.clear_cache()
        self._last_context_hash = context_hash
```

**Статус**: ⚠️ PARTIAL — метод существует, но не вызывается

---

### 2. Surprise System Failure (CRITICAL)

**Симптомы**:
```json
{
  "surprise": "",
  "surprise_source": "none",
  "reason": "missing_tokens",
  "token_count": 0,
  "token_logprob_mean": null
}
```

**Проблема**: llama-cpp-python не возвращает logprobs, система падает на fallback.

**Корневая причина**: Отсутствует параметр `logprobs=True` в gen_kwargs.

**Текущий код** (saiga_backend.py:455):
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

**Требуемое исправление**:
```python
gen_kwargs = {
    'top_k': params.get('top_k', 40),
    'top_p': params.get('top_p', 0.95),
    'temperature': params.get('temperature', 0.3),
    'repeat_penalty': params.get('repeat_penalty', 1.1),
    'max_tokens': max(64, int(params.get('max_new_tokens', 64))),
    'stream': False,
    'logprobs': True,  # ✅ ДОБАВИТЬ
}
```

**Последствия**:
- `prediction_error = 0` → нет влияния на curiosity
- `intrinsic_reward = 0` → нет обучения
- Агент не реагирует на неожиданности

**Статус**: ❌ NOT FIXED

---

### 3. Memory Context Not Passed to LLM (CRITICAL)

**Симптомы**:
```json
{
  "obs_len": 93,
  "mem_len": 0,  // ❌ ПАМЯТЬ НЕ ПЕРЕДАЁТСЯ
  "total_len": 93
}
```

**Проблема**: Память извлекается (3 результата), но НЕ передаётся в промпт модели.

**Корневая причина** (saiga_backend.py:~420):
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

**Последствия**:
- Агент не помнит прошлые разговоры
- Нет обучения через опыт
- Каждый ответ генерируется "с нуля"

**Статус**: ❌ НАМЕРЕННО ОТКЛЮЧЕНО (для диагностики, но забыли включить обратно)

---

### 4. Arousal Death Spiral (CRITICAL)

**Симптомы**:
```json
{
  "arousal.decay": {"old": 0.3, "new_raw": 0.285},
  "arousal.decay_bounded": {"new_bounded": 0.10712541739775572},
  "arousal.after_bound": {"new_val_bounded": 0.001}  // ❌ ЗАСТРЯЛО
}
```

**Проблема**: Arousal падает до 0.001 и застревает там навсегда.

**Корневая причина**:
1. Decay слишком агрессивный (0.95 каждый шаг)
2. `soft_bound(min_asymptote=0.001)` создаёт "мёртвую зону"
3. Нет механизма восстановления

**Последствия**:
- Низкий arousal → низкая реактивность
- Агент "засыпает"
- Нет эмоциональных реакций

**Решение**:
```python
# config.py
EMOTION_AROUSAL_MIN = 0.15  # Было 0.001
EMOTION_DECAY_FAST = 0.98  # Было 0.95 (медленнее)

# emotional_bounds.py
def soft_bound(v, min_asymptote=0.15, max_asymptote=0.85):
    # Поднять минимум с 0.001 до 0.15
    pass
```

**Статус**: ❌ NOT FIXED

---

### 5. Novelty Near Zero (CRITICAL)

**Симптомы**:
```json
{
  "novelty": 0.03,  // ❌ ПОЧТИ НОЛЬ
  "novelty_source": "tfidf"
}
```

**Проблема**: Всё кажется "знакомым", даже новые ситуации.

**Корневая причина**:
1. TF-IDF матрица переполнена (123 документа, 704 фичи)
2. Все новые тексты похожи на старые
3. Adaptive threshold не работает

**Последствия**:
- `curiosity` не растёт
- Нет исследовательского поведения
- Агент скучает

**Решение**:
```python
# Очистка старых воспоминаний
def cleanup_forgotten_memories(self, threshold=0.1):
    # Удалить воспоминания с retention < 0.1
    pass

# Адаптивный порог
def get_adaptive_threshold(self, internal_state):
    # Понизить порог при высоком curiosity
    pass
```

**Статус**: ❌ NOT FIXED

---

### 6. Three Conflicting Memory Systems (CRITICAL)

**Проблема**: Три системы работают независимо и конфликтуют:

1. **LLM KV-Cache** (llama.cpp)
   - Кэширует 42 токена
   - Не очищается при смене контекста
   - Возвращает идентичные ответы

2. **ChromaDB** (векторная БД)
   - Извлекает 3 воспоминания
   - НЕ передаёт их в LLM
   - Переполнена дубликатами

3. **Internal World** (3D карта)
   - Добавляет точки
   - Изолирован от остальных систем
   - Не влияет на генерацию

**Последствия**:
- Нет координации
- Дубликаты данных
- Противоречивое поведение

**Решение**: Создать `MemoryCoordinator`

```python
class MemoryCoordinator:
    def __init__(self, chroma_db, internal_world, llm_brain):
        self.chroma = chroma_db
        self.world = internal_world
        self.llm = llm_brain
    
    def add_experience(self, text, embedding, emotional_state):
        # 1. Проверить дубликаты (cosine similarity)
        if self._is_duplicate(embedding):
            return None
        
        # 2. Добавить в ChromaDB
        memory_id = self.chroma.add_memory(text, embedding)
        
        # 3. Добавить точку в Internal World
        point = self.world.add_point(text, embedding, emotional_state)
        point.memory_id = memory_id
        
        # 4. Очистить LLM cache (контекст изменился)
        self.llm.clear_cache()
        
        return memory_id
    
    def retrieve_context(self, query, n_results=3):
        # 1. Извлечь из ChromaDB
        memories = self.chroma.retrieve_memories(query, n_results)
        
        # 2. Найти соседние точки в Internal World
        nearby_points = self.world.find_nearby(query_embedding, k=5)
        
        # 3. Объединить и дедуплицировать
        context = self._merge_and_deduplicate(memories, nearby_points)
        
        # 4. Форматировать для LLM
        return self._format_context(context)
```

**Статус**: ❌ NOT IMPLEMENTED

---

## Недостающие признаки сознания

### 1. Episodic Memory (Эпизодическая память)

**Что это**: Способность вспомнить "что было между 10:00 и 11:00".

**Почему важно**: Без временной последовательности нет автобиографического "Я".

**Текущее состояние**: ❌ Отсутствует

**Решение**:
```python
class EpisodicMemory:
    def recall_sequence(self, from_time, to_time):
        # Вспомнить события в хронологическом порядке
        pass
    
    def recall_context(self, event_id):
        # Вспомнить контекст вокруг события
        pass
```

---

### 2. Persistent Self-Model (Автобиографическое "Я")

**Что это**: Идентичность, которая сохраняется между сессиями.

**Почему важно**: Без этого агент "рождается заново" каждый раз.

**Текущее состояние**: ❌ Отсутствует

**Решение**:
```python
class PersistentSelfModel:
    def save(self, path='data/self_model.json'):
        # Сохранить черты, ценности, историю
        pass
    
    def load(self, path='data/self_model.json'):
        # Восстановить идентичность
        pass
```

---

### 3. Theory of Mind (Моделирование других)

**Что это**: Понимание, что другие имеют свои мысли/чувства.

**Почему важно**: Без этого нет социального взаимодействия.

**Текущее состояние**: ❌ Отсутствует

**Решение**:
```python
class TheoryOfMind:
    def model_caretaker(self, utterance, context):
        # Что воспитатель думает/чувствует?
        pass
    
    def predict_reaction(self, my_action):
        # Как воспитатель отреагирует?
        pass
```

---

### 4. Inner Voice (Внутренний диалог)

**Что это**: Способность "разговаривать с собой".

**Почему важно**: Признак самосознания.

**Текущее состояние**: ⚠️ PARTIAL (есть internal_monologue, но не полноценный диалог)

**Решение**:
```python
class InnerVoice:
    def self_talk(self, situation):
        # "Что мне делать? Может быть..."
        pass
    
    def self_question(self):
        # "Почему я так поступил?"
        pass
```

---

### 5. Future Projection (Планирование будущего)

**Что это**: Симуляция будущих событий.

**Почему важно**: Без этого нет целенаправленного поведения.

**Текущее состояние**: ⚠️ PARTIAL (есть action_planner, но нет симуляции)

**Решение**:
```python
class FutureProjection:
    def simulate_outcome(self, action, context):
        # Что произойдёт, если я сделаю X?
        pass
    
    def plan_sequence(self, goal):
        # Какие шаги приведут к цели?
        pass
```

---

## Метрики деградации

### Текущее состояние (2025-12-01)

| Метрика | Значение | Норма | Статус |
|---------|----------|-------|--------|
| Arousal | 0.001 | 0.3-0.7 | 🔴 CRITICAL |
| Novelty | 0.03 | 0.3-0.7 | 🔴 CRITICAL |
| Surprise | "" (empty) | 5-15 | 🔴 CRITICAL |
| Memory Context | 0 chars | 100-300 | 🔴 CRITICAL |
| Curiosity | 0.56 | 0.5-0.8 | 🟡 LOW |
| Trust | 0.50 | 0.4-0.6 | 🟢 OK |
| Valence | 0.49 | 0.4-0.6 | 🟢 OK |

**Вывод**: 4/7 критических метрик в красной зоне. Система нефункциональна.

---

## Приоритизация исправлений

### P0 — Критично (Неделя 1)

1. **T-MEMORY-001**: LLM Cache Management
   - Добавить вызов `clear_cache()` при смене контекста
   - Оценка: 0.5 дня

2. **T-MEMORY-002**: Surprise System Fix
   - Добавить `logprobs=True` в gen_kwargs
   - Оценка: 0.5 дня

3. **T-MEMORY-003**: Re-enable Memory Context
   - Раскомментировать передачу memory_context в промпт
   - Оценка: 0.5 дня

4. **T-MEMORY-004**: Arousal Floor Fix
   - Поднять EMOTION_AROUSAL_MIN с 0.001 до 0.15
   - Оценка: 0.5 дня

5. **T-MEMORY-005**: Memory Coordinator
   - Создать координатор трёх систем
   - Оценка: 2 дня

**Итого P0**: 4 дня

### P1 — Важно (Неделя 2)

6. **T-MEMORY-006**: Enhanced Deduplication
   - Cosine similarity для дедупликации
   - Оценка: 1 день

7. **T-MEMORY-007**: Episodic Memory
   - Временная последовательность событий
   - Оценка: 2 дня

8. **T-MEMORY-008**: Persistent Self-Model
   - Сохранение идентичности между сессиями
   - Оценка: 2 дня

**Итого P1**: 5 дней

### P2 — Желательно (Неделя 3)

9. **T-MEMORY-009**: Theory of Mind
   - Моделирование ментального состояния других
   - Оценка: 3 дня

10. **T-MEMORY-010**: Inner Voice
    - Внутренний диалог
    - Оценка: 2 дня

11. **T-MEMORY-011**: Future Projection
    - Планирование через симуляцию
    - Оценка: 2 дня

**Итого P2**: 7 дней

---

## Ожидаемые результаты

### После P0 (Неделя 1)

- ✅ Агент генерирует разные ответы на разные контексты
- ✅ Surprise работает, влияет на curiosity
- ✅ Память передаётся в LLM
- ✅ Arousal > 0.15 в 95% случаев
- ✅ Три системы координированы

### После P1 (Неделя 2)

- ✅ Нет дубликатов в топ-3 воспоминаниях
- ✅ Агент помнит временную последовательность
- ✅ Идентичность сохраняется между сессиями

### После P2 (Неделя 3)

- ✅ Агент понимает, что другие имеют свои мысли
- ✅ Внутренний диалог ("Что мне делать?")
- ✅ Планирование через симуляцию будущего

---

## Заключение

Система памяти Ontogen находится в критическом состоянии. **Без исправления P0 проблем дальнейшее развитие невозможно.** Iteration J должна быть выполнена НЕМЕДЛЕННО, до любых других задач.

**Рекомендация**: Остановить все работы над Iteration K (Phenomenal Consciousness) до завершения Iteration J.

---

**Автор**: Amazon Q  
**Дата**: 2025-12-01  
**Версия**: 1.0
