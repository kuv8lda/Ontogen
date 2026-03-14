# КРИТИЧЕСКИЕ ИСПРАВЛЕНИЯ — НЕМЕДЛЕННО

**Дата**: 2025-12-01  
**Статус**: 🔴 EMERGENCY  
**Срок**: 4 дня

---

## Что сломано

1. **LLM кэширует ответы** → идентичные ответы
2. **Surprise = 0** → нет обучения
3. **Память отключена** → агент не помнит
4. **Arousal = 0.001** → агент "спит"
5. **Три системы конфликтуют** → хаос

---

## Что делать (4 дня)

### День 1: Surprise + Memory

#### Утро: Добавить `logprobs=True`

**Файл**: `src/core/saiga_backend.py` (строка ~455)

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

#### День: Включить память

**Файл**: `src/core/saiga_backend.py` (строка ~420)

```python
def _create_prompt(self, observation: str, memory_context: str = '', ...):
    parts = []
    if observation and observation.strip():
        parts.append(observation.strip())
    # ✅ РАСКОММЕНТИРОВАТЬ
    if memory_context and memory_context.strip():
        parts.append("(Прошлый опыт: " + memory_context.strip() + ")")
    return "\\n\\n".join(parts)
```

---

### День 2: Cache + Arousal

#### Утро: Убедиться что cache очищается

**Файл**: `src/core/saiga_backend.py` (метод `think`)

Проверить что вызывается:
```python
if self._last_context_hash != context_hash:
    self.clear_cache()  # ✅ Должно вызываться
```

#### День: Поднять минимум arousal

**Файл**: `config.py`

```python
EMOTION_AROUSAL_MIN = 0.15  # Было 0.001
EMOTION_DECAY_FAST = 0.98   # Было 0.95
```

**Файл**: `src/core/emotional_bounds.py`

```python
def soft_bound(v, min_asymptote=0.15, max_asymptote=0.85):  # Было 0.001
    # ...
```

---

### День 3-4: Memory Coordinator

**Создать**: `src/core/memory_coordinator.py`

Координирует три системы:
1. LLM KV-Cache
2. ChromaDB
3. Internal World

См. полный код в `docs/ITERATION_J_EMERGENCY_PLAN.md`

---

## Проверка

```bash
# Запустить тесты
python -m pytest tests/ -v

# Запустить агента
python run_ontogen.py

# Проверить логи
tail -f logs/latest.log | grep -E "(surprise|arousal|mem_len)"
```

**Ожидаемые метрики**:
- Arousal: >= 0.15 (было 0.001)
- Surprise: 5-15 (было "")
- Memory Context: 100-300 chars (было 0)

---

## Документация

- **Диагностика**: `docs/MEMORY_DIAGNOSIS.md`
- **План действий**: `docs/ITERATION_J_EMERGENCY_PLAN.md`
- **TODO**: `docs/TODO.md` (обновлён)

---

**ВАЖНО**: Без этих исправлений дальнейшее развитие НЕВОЗМОЖНО.

Все остальные задачи (Iteration K, Phenomenal Consciousness) ОТЛОЖЕНЫ до завершения Iteration J.
