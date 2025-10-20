# Thread Guard Integration Hardening (T-P1-023)

## Обзор

Thread Guard — механизм мониторинга количества активных потоков с автоматическими действиями при превышении лимитов. Предотвращает деградацию производительности из-за чрезмерного роста числа потоков.

## Компоненты

### Модуль: `src/core/thread_guard.py`

#### Функция `check_thread_count()`

Проверяет текущее количество активных потоков.

**Параметры:**
- `soft_limit`: порог для предупреждения
- `hard_limit`: порог для отключения фоновых задач

**Возвращает:**
```python
{
    'count': int,           # Текущее количество потоков
    'soft_exceeded': bool,  # Превышен ли soft limit
    'hard_exceeded': bool,  # Превышен ли hard limit
    'action_needed': bool,  # Нужно ли применять hard action
    'soft_limit': int,      # Значение soft limit
    'hard_limit': int       # Значение hard limit
}
```

#### Функция `apply_thread_guard_action()`

Применяет действия при превышении лимитов.

**Параметры:**
- `status`: результат check_thread_count()
- `config_module`: модуль config для изменения флагов (опционально)

**Возвращает:**
- `True` если были применены действия
- `False` если действия не требовались

**Поведение:**

1. **Soft limit exceeded:**
   - Логирует событие `thread.guard.soft`
   - Включает рекомендацию: `ONT_MEMORY_TFIDF_BACKGROUND_REBUILD=0`
   - Дедупликация: не логирует повторно для того же count

2. **Hard limit exceeded:**
   - Устанавливает `config.MEMORY_TFIDF_BACKGROUND_REBUILD = False`
   - Логирует событие `thread.guard.hard`
   - Идемпотентно: повторные вызовы не дублируют действия

#### Функция `is_background_disabled()`

Проверяет отключены ли фоновые задачи.

**Возвращает:** `bool`

#### Функция `reset_guard_state()`

Сброс внутреннего состояния guard (для тестов).

## Интеграция

Guard интегрирован в `OntogenSystem.run()` и вызывается каждые `THREAD_GUARD_POLL_EVERY` шагов.

```python
if THREAD_GUARD_POLL_EVERY > 0 and (step_counter % THREAD_GUARD_POLL_EVERY == 0):
    status = check_thread_count(THREAD_SOFT_LIMIT, THREAD_DISABLE_BACKGROUND_AT)
    apply_thread_guard_action(status, config_module)
```

## Конфигурация

### Переменные окружения

```bash
# Частота проверки (каждые N шагов, 0 = отключено)
ONT_THREAD_GUARD_POLL_EVERY=25

# Soft limit: порог для предупреждения
ONT_THREAD_SOFT_LIMIT=120

# Hard limit: порог для отключения фоновых задач
ONT_THREAD_DISABLE_BACKGROUND_AT=160
```

### Config параметры

```python
THREAD_GUARD_POLL_EVERY = int(os.getenv('ONT_THREAD_GUARD_POLL_EVERY', '25'))
THREAD_SOFT_LIMIT = int(os.getenv('ONT_THREAD_SOFT_LIMIT', '120'))
THREAD_DISABLE_BACKGROUND_AT = int(os.getenv('ONT_THREAD_DISABLE_BACKGROUND_AT', '160'))
```

## События

### thread.guard.sample

Логируется каждые `THREAD_GUARD_POLL_EVERY` шагов:

```json
{
  "event": "thread.guard.sample",
  "threads": 85,
  "soft_limit": 120,
  "hard_limit": 160,
  "soft_exceeded": false,
  "hard_exceeded": false,
  "disable_background_rebuild": false
}
```

### thread.guard.soft

Логируется при превышении soft limit:

```json
{
  "level": "WARNING",
  "msg": "thread.guard.soft",
  "count": 135,
  "soft_limit": 120,
  "recommendation": "Consider: ONT_MEMORY_TFIDF_BACKGROUND_REBUILD=0"
}
```

### thread.guard.hard

Логируется при превышении hard limit:

```json
{
  "level": "WARNING",
  "msg": "thread.guard.hard",
  "count": 175,
  "hard_limit": 160,
  "action": "disabled_background_rebuild"
}
```

## Действия при превышении

### Soft Limit (120 потоков по умолчанию)

- ✅ Логирование предупреждения
- ✅ Рекомендация отключить фоновые rebuild
- ❌ Автоматических изменений конфигурации нет

### Hard Limit (160 потоков по умолчанию)

- ✅ Автоматическое отключение `MEMORY_TFIDF_BACKGROUND_REBUILD`
- ✅ Логирование критического события
- ✅ Идемпотентность (повторные вызовы безопасны)

## Тестирование

### Unit тесты: `tests/test_thread_guard.py`

- `test_check_thread_count_below_limits` — нормальное состояние
- `test_check_thread_count_soft_exceeded` — превышение soft limit
- `test_check_thread_count_hard_exceeded` — превышение hard limit
- `test_apply_action_soft_limit` — применение soft action
- `test_apply_action_hard_limit` — применение hard action
- `test_apply_action_hard_limit_with_config` — изменение config
- `test_apply_action_idempotent` — идемпотентность hard action
- `test_no_action_below_limits` — отсутствие действий ниже лимитов
- `test_soft_warning_deduplication` — дедупликация soft warnings

## Производительность

- Overhead: ~0.5ms на проверку (вызов threading.active_count())
- Частота: каждые 25 шагов по умолчанию
- Не влияет на hot path генерации

## Рекомендации

### При получении soft warning:

1. Проверьте количество потоков: `threading.active_count()`
2. Рассмотрите отключение фоновых rebuild:
   ```bash
   ONT_MEMORY_TFIDF_BACKGROUND_REBUILD=0
   ```
3. Увеличьте soft limit если система справляется:
   ```bash
   ONT_THREAD_SOFT_LIMIT=150
   ```

### При срабатывании hard limit:

1. Фоновые rebuild автоматически отключены
2. Проверьте логи на утечки потоков
3. Рассмотрите увеличение hard limit:
   ```bash
   ONT_THREAD_DISABLE_BACKGROUND_AT=200
   ```
4. Перезапустите систему для сброса состояния

## История

- **2025-01-20**: Реализация T-P1-023 (Iteration A)
- Создан модуль thread_guard.py
- Интеграция в OntogenSystem.run()
- 9 unit тестов
- Замена старой inline реализации на модульную
