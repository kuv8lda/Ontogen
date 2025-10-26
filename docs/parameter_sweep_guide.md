# Parameter Sweep Guide (T-P2-024)

## Обзор

Скрипт `scripts/tuning/parameter_sweep.py` выполняет систематический перебор параметров динамики состояния для поиска оптимальных конфигураций.

## Расширенные параметры (Iteration B)

### Базовые параметры (всегда активны)
- `surprise_divisor`: [10.0, 20.0, 40.0]
- `surprise_arousal_gain`: [0.08, 0.15, 0.25]
- `novelty_curiosity_gain`: [0.05, 0.12]
- `valence_curiosity_gain`: [0.02, 0.05]

### Расширенные параметры (флаг `--include-thresholds`)
- `SEMANTIC_NOVELTY_ALPHA`: [0.3, 0.5, 0.7] — вес семантической новизны
- `EMOTION_DECAY_FAST`: [0.05, 0.08, 0.1] — скорость затухания эмоций
- `MOOD_DECAY_SLOW`: [0.005, 0.008, 0.01] — скорость затухания настроения
- `TRUST_SAT_CAP`: [0.90, 0.95, 0.98] — порог насыщения доверия
- `VALENCE_SAT_CAP`: [0.90, 0.95, 0.98] — порог насыщения валентности

## Использование

### Базовый sweep (быстрый)
```bash
python scripts/tuning/parameter_sweep.py
```

### Расширенный sweep с новыми параметрами
```bash
python scripts/tuning/parameter_sweep.py --include-thresholds
```

### Плотный grid (больше точек)
```bash
python scripts/tuning/parameter_sweep.py --dense --include-thresholds
```

### С mapping V2
```bash
python scripts/tuning/parameter_sweep.py --include-thresholds --mapping-v2
```

## Выходные файлы

### Основные
- `logs/tuning/sweep_results.csv` — сводная таблица всех прогонов
- `logs/tuning/sweep_arousal.html` — интерактивная визуализация (plotly)
- `logs/tuning/sweep_arousal.png` — статичный график (matplotlib fallback)

### Детальные (per-run)
- `logs/tuning/runs/run_*.json` — временные ряды состояния для каждого прогона
- `logs/tuning/runs/run_*.csv` — табличный формат временных рядов
- `logs/tuning/metadata_*.json` — метаданные sweep (timestamp, grid sizes)

## Формат CSV

Колонки:
- Параметры: `surprise_divisor`, `surprise_gain`, `novelty_gain`, `valence_gain`
- Расширенные: `semantic_alpha`, `emotion_decay_fast`, `mood_decay_slow`, `trust_sat_cap`, `valence_sat_cap`
- Результаты: `arousal_before/after`, `curiosity_before/after`, `trust_before/after`, `valence_before/after`

## Анализ результатов

### Быстрый анализ
```bash
python scripts/tuning/aggregate_runs.py logs/tuning/sweep_results.csv
```

### Поиск оптимальных параметров
1. Отсортировать CSV по целевой метрике (например, `curiosity_after`)
2. Выбрать топ-5 конфигураций
3. Запустить полные сценарии с этими параметрами
4. Сравнить долгосрочную динамику

## Рекомендации

### Для стабильности
- Начать с базового sweep без `--include-thresholds`
- Проверить что все прогоны завершаются без ошибок
- Затем добавить расширенные параметры

### Для исследований
- Использовать `--dense` для более детального покрытия
- Комбинировать с `--mapping-v2` для сравнения V1 vs V2
- Сохранять metadata для воспроизводимости

### Для производительности
- Базовый sweep: ~18 прогонов (~30 сек)
- С `--include-thresholds`: ~54 прогона (~2 мин)
- С `--dense --include-thresholds`: ~300+ прогонов (~15 мин)

## Связанные документы
- [genparams_non_linear.md](genparams_non_linear.md) — mapping V1 vs V2
- [multilayer_decay.md](multilayer_decay.md) — decay параметры
- [state_trust_valence_buffer.md](state_trust_valence_buffer.md) — saturation caps

---
Версия: v1 (T-P2-024 completed)
