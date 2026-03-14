# Unified Decay System

## Проблема

Две независимые системы decay работали параллельно без синхронизации:

1. **Internal World (TrajectoryTracker)**: `accessibility` decay (зарастание путей)
2. **Memory (классическая)**: `retention` decay (забывание содержания)

Результат: рассинхронизация — точка может быть "забыта" (accessibility=0.1), но память свежая (retention=0.9).

## Решение

### Связывание систем

**MemoryPoint** теперь содержит `memory_id` — ссылку на запись в ChromaDB:

```python
@dataclass
class MemoryPoint:
    memory_id: Optional[str] = None  # Link to Memory system
```

### Стратегия синхронизации

1. **При добавлении опыта**:
   - Создаём запись в Memory → получаем `memory_id`
   - Создаём точку в Internal World с `memory_id`

2. **Decay применяется к обоим**:
   - `accessibility` (Internal World) — быстрый decay (зарастание путей)
   - `retention` (Memory) — медленный decay (забывание содержания)

3. **Cleanup учитывает оба**:
   - Если `accessibility < 0.1` **И** `retention < 0.1` → удаляем полностью
   - Если только `accessibility < 0.1` → точка "зарастает", но память остаётся (можно вспомнить через поиск)

### Конфигурация

```bash
# Internal World decay (быстрый)
export ONT_INTERNAL_WORLD_DECAY_ENABLE=1
export INTERNAL_WORLD_DECAY_EVERY=10  # каждые 10 шагов
export INTERNAL_WORLD_DECAY_RATE=0.95  # 5% decay

# Memory decay (медленный)
export ONT_MEMORY_DECAY_ENABLE=1
export MEMORY_DECAY_HALF_LIFE_DAYS=7.0  # 7 дней полураспад
```

### Поведение

**Сценарий 1: Частое посещение**
- `accessibility = 1.0` (путь свежий)
- `retention = 0.9` (память свежая)
- **Результат**: точка доступна, память полная

**Сценарий 2: Долгое отсутствие**
- `accessibility = 0.05` (путь зарос)
- `retention = 0.3` (память слабая)
- **Результат**: точка недоступна, но память можно восстановить через поиск

**Сценарий 3: Полное забывание**
- `accessibility = 0.05` (путь зарос)
- `retention = 0.05` (память почти забыта)
- **Результат**: точка и память удаляются при cleanup

### Преимущества

1. **Естественное забывание**: неиспользуемые пути зарастают быстро, содержание забывается медленно
2. **Восстановление**: можно "вспомнить" забытую точку через семантический поиск
3. **Эффективность**: cleanup удаляет только полностью забытые воспоминания
4. **Реалистичность**: имитирует человеческую память (путь забывается, но содержание остаётся)

## Интеграция

Изменения в `core.py`:

1. При создании точки сохраняем в Memory и получаем `memory_id`
2. Привязываем `memory_id` к точке
3. При decay синхронизируем оба механизма
4. Cleanup удаляет точки с двойным забыванием

## Тестирование

```python
# Проверка связывания
point = system.internal_world.points[-1]
assert point.memory_id is not None

# Проверка decay синхронизации
# После 100 шагов без посещения
assert point.accessibility < 0.3
retention = system.memory.decay_tracker.calculate_retention(point.memory_id)
assert retention < 0.5

# Проверка cleanup
stats = system.memory.cleanup_forgotten_memories(threshold=0.1)
assert stats['forgotten'] > 0
```

## Статус

✅ **IMPLEMENTED** — Unified decay интегрирован в production код
