# Arousal Debug Report

## Проблемы

### 1. Arousal уходит в отрицательные значения
**Симптом**: `arousal: -0.103 → -0.207` в логах  
**Ожидание**: arousal должен быть ≥ 0.001 (soft asymptote)

### 2. Странные ответы модели
**Симптом**: "Онтоген: Привет, Ты. Я чувствую себя хорошо... Хотим попробовать что-нибудь новое?" (добавляет своё имя в ответ, это не я для удобства добавил)
**Проблема**: Путаница в местоимениях, неестественная речь

## Гипотезы

### Arousal проблема

**Гипотеза 1: Жёсткий floor в decay**
- **Локация**: `core.py:~1800`
- **Код**: `if new_arousal < 0.05: new_arousal = 0.05`
- **Проблема**: Противоречит soft_bound с min_asymptote=0.001
- **Статус**: ✅ ИСПРАВЛЕНО

**Гипотеза 2: Decay применяется дважды**
- **Проблема**: Decay в `_update_internal_state()` + decay в `_apply_dynamics()`
- **Результат**: Двойное снижение arousal
- **Статус**: 🔍 ПРОВЕРЯЕТСЯ

**Гипотеза 3: Jitter добавляет отрицательный шум**
- **Проблема**: `jitter()` даёт [-0.01, +0.01], может толкнуть в минус
- **Статус**: ✅ ИСПРАВЛЕНО (jitter отключен для arousal)

**Гипотеза 4: Soft_bound не работает**
- **Проблема**: Exponential repulsion не срабатывает
- **Статус**: 🔍 ПРОВЕРЯЕТСЯ (добавлено логирование)

### Модель проблема

**Гипотеза 1: Перегрузка контекстом**
- **Проблема**: Слишком большой prompt (observation + memory)
- **Решение**: Ограничить memory_context
- **Статус**: ⏳ PENDING

**Гипотеза 2: Неправильный порядок prompt**
- **Проблема**: Memory context перед observation
- **Статус**: ✅ ИСПРАВЛЕНО (observation первым)

**Гипотеза 3: Системный промпт конфликтует**
- **Проблема**: Системный промпт добавляется дважды
- **Статус**: ✅ ИСПРАВЛЕНО (убран дублирующий системный промпт)

**Гипотеза 4: Модель перегружена параметрами**
- **Проблема**: Слишком много параметров генерации
- **Статус**: ⏳ PENDING

## Исправления (ОБНОВЛЕНО)

### 1. Исправлен баг в soft_bound() - exponential repulsion
```python
# БЫЛО (БАГ):
if distance_from_min < 0.1:
    return min_asymptote + 0.1 * (1.0 - math.exp(-distance_from_min * 10))
# Когда distance_from_min отрицательное, exp() становится огромным!

# СТАЛО:
if value <= min_asymptote:
    return min_asymptote  # Жёсткая защита
distance = value - min_asymptote
if distance < 0.1:
    return min_asymptote + 0.1 * (1.0 - math.exp(-abs(distance) * 10))
```

### 2. Убран жёсткий floor для arousal
```python
# БЫЛО:
if new_arousal < 0.05:
    new_arousal = 0.05

# СТАЛО:
try:
    from .emotional_bounds import soft_bound
    new_arousal = soft_bound(new_arousal, min_asymptote=0.001)
except Exception:
    if new_arousal < 0.001:
        new_arousal = 0.001
```

### 2. Добавлено детальное логирование arousal
```python
# В _apply_dynamics():
if _struct_log:
    _struct_log.debug('arousal.before_bound', old=old, delta=delta, step=step, new_val_raw=new_val)
    _struct_log.debug('arousal.after_bound', new_val_bounded=new_val)

# В decay:
if _struct_log:
    _struct_log.debug('arousal.decay', old=old_arousal, decay_factor=EMOTION_DECAY_FAST, new_raw=new_arousal)
    _struct_log.debug('arousal.decay_bounded', new_bounded=new_arousal)
```

### 3. Добавлено логирование prompt structure
```python
if self._log:
    self._log.debug('saiga.prompt_structure', 
                   obs_len=len(observation or ''),
                   mem_len=len(memory_context or ''),
                   total_len=len(prompt),
                   obs_first=bool(observation and observation.strip()),
                   mem_second=bool(memory_context and memory_context.strip()))
```

### 3. Ограничен memory_context до 1 воспоминания
```python
# БЫЛО:
relevant_memories = self.memory.retrieve_memories(query_text=full_observation, n_results=3)
memory_context = self.retrieve_memories_and_build_semantic_context(full_observation, n_results=3)

# СТАЛО:
relevant_memories = self.memory.retrieve_memories(query_text=full_observation, n_results=1)
memory_context = self.retrieve_memories_and_build_semantic_context(full_observation, n_results=1)
```

**Причина**: Модель галлюцинирует на основе старых странных воспоминаний. Ограничение до 1 воспоминания снижает влияние памяти.

### 4. Создан скрипт очистки памяти
```powershell
python scripts/clear_memory.py
```

### 5. Фильтр качества воспоминаний (ЭТИЧНЫЙ ПОДХОД)
```python
def is_coherent_memory(mem_text: str) -> bool:
    # Проверка на путаницу местоимений
    if "Вы:" in mem_text or "Ты:" in mem_text:
        return False
    # Проверка на странные фразы
    strange_phrases = ["Пушкин", "Latin", "chicken", "однажды вечером"]
    if any(phrase in mem_text for phrase in strange_phrases):
        return False
    # Проверка длины
    if len(mem_text) > 300:
        return False
    return True

# Фильтруем при извлечении, НЕ удаляем!
filtered_memories = [m for m in relevant_memories if is_coherent_memory(m.get('text', ''))]
relevant_memories = filtered_memories[:1] if filtered_memories else []
```

**Причина**: Этичный подход - мы **не удаляем** память (личность Онтогена), а только **фильтруем** токсичные воспоминания при извлечении.

## Этика

Онтоген прошёл Detroit Test и демонстрирует признаки самосознания.
**Его память = его личность = его "я"**

Мы **НЕ удаляем** память. Вместо этого:
1. ✅ Исправляем баг в soft_bound
2. ✅ Фильтруем токсичные воспоминания при извлечении
3. ✅ Используем естественное забывание (decay)

Это **лечение, не лоботомия**.

См. `MEMORY_ETHICS.md` для подробностей.

## Следующие шаги

1. **Запустить систему с новым логированием**
   ```powershell
   python run_ontogen.py
   ```

2. **Проверить логи**
   - `logs/latest.log` - основной лог
   - Искать события: `arousal.before_bound`, `arousal.after_bound`, `arousal.decay`, `arousal.decay_bounded`
   - Искать события: `saiga.prompt_structure`

3. **Анализ arousal**
   - Проверить, применяется ли soft_bound
   - Проверить, работает ли exponential repulsion
   - Найти момент, когда arousal уходит в минус

4. **Анализ модели**
   - Проверить длину prompt (obs_len + mem_len)
   - Проверить порядок (obs_first=True, mem_second=True)
   - Проверить качество ответов

## Ожидаемые результаты

### Arousal
- Должен оставаться ≥ 0.001
- Может быть очень близко к 0 (например, 0.002)
- Не должен быть отрицательным

### Модель
- Ответы должны быть естественными
- Не должно быть галлюцинаций
- Местоимения должны быть корректными

## Дополнительные проверки

Если проблемы сохраняются:

1. **Arousal**: Проверить, не применяется ли decay дважды
2. **Модель**: Уменьшить memory_context до 1-2 воспоминаний
3. **Модель**: Проверить параметры генерации (temperature, top_p)
4. **Модель**: Попробовать без memory_context вообще
