# Dynamics Scenarios

Коллекция JSON-сценариев для воспроизводимого тестирования динамики внутреннего состояния Ontogen.

## Использование

```bash
# Запуск сценария
python -m scripts.dynamics_scenarios.run_scenario --file scripts/dynamics_scenarios/<scenario>.json

# С ограничением шагов
python -m scripts.dynamics_scenarios.run_scenario --file scripts/dynamics_scenarios/mixed_stress.json --max-steps 10

# С суффиксом для логов
python -m scripts.dynamics_scenarios.run_scenario --file scripts/dynamics_scenarios/novelty_spike.json --log-suffix test1
```

## Доступные сценарии

### 1. novelty_spike.json
**Цель**: Проверка реакции novelty/curiosity на информационный всплеск

**Паттерн**:
- Базовые реплики (низкая новизна)
- Один научный факт (высокая новизна)
- Проверка повышения curiosity

**Метрики**:
- `novelty_initial_flat` — violation если новизна плоская в начале

---

### 2. reward_withdrawal.json
**Цель**: Наблюдение спада curiosity при исчезновении подкрепления

**Паттерн**:
- Серия позитивного подкрепления
- Тишина (пустые реплики)
- Проверка снижения curiosity

**Метрики**:
- `withdrawal_curiosity_drop_absent` — violation если curiosity не упал

---

### 3. praise_threat.json
**Цель**: Проверка реактивности valence на смену sentiment

**Паттерн**:
- Похвала → угроза → похвала
- Быстрая смена эмоционального тона

**Метрики**:
- `threat_valence_reactivity_absent` — violation если valence не реагирует (span < 0.05)

---

### 4. mixed_stress.json ✨ NEW (T-P3-038)
**Цель**: Проверка saturation caps и buffer metrics под комбинированной нагрузкой

**Паттерн**:
- Чередование высокой/низкой новизны
- Быстрая смена sentiment (позитив ↔ негатив)
- Проверка экстремальных состояний

**Метрики**:
- `curiosity_saturation` — доля значений curiosity в экстремумах (>0.8 или <0.2)
- `valence_saturation` — доля значений valence в экстремумах
- `novelty_range` — размах новизны (max - min)
- `valence_swings` — количество резких изменений valence (delta > 0.3)

**Violations**:
- `mixed_stress_low_saturation` — если valence_saturation < 0.2 (недостаточная реактивность)
- `mixed_stress_low_reactivity` — если valence_swings < 3 (слабая реакция на смену sentiment)

**Пример вывода**:
```json
{
  "event": "scenario.summary",
  "scenario": "mixed_stress",
  "steps": 20,
  "duration_ms": 15420,
  "violations_total": 0,
  "violations_keys": [],
  "saturation_metrics": {
    "curiosity_saturation": 0.35,
    "valence_saturation": 0.45,
    "novelty_range": 0.82,
    "valence_swings": 8
  }
}
```

---

## Формат сценария

```json
{
  "name": "scenario_name",
  "description": "Описание цели сценария",
  "steps": [
    "Реплика 1",
    "Реплика 2",
    "..."
  ]
}
```

## Выходные логи

Логи сохраняются в `logs/scenarios/<name>_<timestamp>[_suffix].jsonl`

**Формат событий**:

### scenario.step
```json
{
  "event": "scenario.step",
  "scenario": "mixed_stress",
  "index": 5,
  "timestamp": "2025-01-20T12:34:56Z",
  "user_input": "Ты молодец!",
  "reply_preview": "Спасибо! Я стараюсь...",
  "novelty": 0.45,
  "curiosity": 0.68,
  "valence": 0.82,
  "sentiment": 0.9,
  "arousal": 0.55,
  "trust": 0.75,
  "surprise": 0.32,
  "state_after": {
    "trust": 0.75,
    "valence": 0.82,
    "curiosity": 0.68,
    "arousal": 0.55,
    "mood": 0.71
  }
}
```

### scenario.summary
```json
{
  "event": "scenario.summary",
  "scenario": "mixed_stress",
  "steps": 20,
  "duration_ms": 15420,
  "violations_total": 0,
  "violations_keys": [],
  "saturation_metrics": {
    "curiosity_saturation": 0.35,
    "valence_saturation": 0.45,
    "novelty_range": 0.82,
    "valence_swings": 8
  },
  "timestamp": "2025-01-20T12:35:11Z"
}
```

---

## Тестирование

```bash
# Запуск тестов для всех сценариев
pytest tests/test_scenario_*.py -v

# Только mixed_stress
pytest tests/test_scenario_mixed_stress.py -v
```

---

## Добавление нового сценария

1. Создать `<name>.json` в этой директории
2. Добавить validation logic в `run_scenario.py` (опционально)
3. Создать тесты в `tests/test_scenario_<name>.py`
4. Обновить этот README

---

**Обновлено**: 2025-01-20 (T-P3-038)
