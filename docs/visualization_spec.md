# Visualization Spec (Phase 1)

Цель: стандартизировать преобразование структурных событий (особенно `scenario.step` и метрик динамики) в наглядные стабильные артефакты (heatmap / line plots) без тяжёлых зависимостей сверх уже принятого стека (matplotlib / optional seaborn / plotly в Phase 2).

## Принципы
- Бережность: минимальные обязательные зависимости (matplotlib). Plotly / seaborn подключаются опционально.
- Устойчивость: визуализация не должна падать из‑за отсутствия отдельных столбцов — вместо этого логирует предупреждения и пропускает слой.
- Повторяемость: вход = детерминированный JSONL событий (`scenario.step`, `scenario.summary`) либо реконструкция через повторный прогон сценария без генерации.
- Наблюдаемость без шумa: не больше 3–4 первичных графиков на сценарий в Phase 1.

## Источники данных
1. Structured logger JSONL (рекомендуемо):
   - event == `scenario.step` содержит: `index`, `state_before`, `state_after`, `deltas`, `expect_violations`.
   - event == `scenario.summary` содержит агрегаты (используется для метаданных графика).
2. Replay fallback: если JSONL отсутствует — модуль `scenario_runner` повторно прогоняет файл и собирает последовательность `state_after` (без нарушений ожиданий, так как они могут быть уже неисправно вычислены при изменении логики). В журнале помечается `data_source=replay`.

## Нормализуемые ключи состояния
`trust`, `valence`, `curiosity`, `arousal`, `mood` (диапазон [0,1]). В Phase 2 можно добавить `dopamine_spike`.

## Модель данных для визуализации
```text
ScenarioVisualizationData = {
  'name': str,
  'steps': int,
  'variables': ['trust','valence','curiosity','arousal','mood'],
  'values': { var: [float|None]*steps },     # state_after по каждому шагу
  'deltas': { var: [float|None]*steps },     # delta (after - before)
  'violations': [ { 'step': int, 'key': str, 'rule': str } ],
  'meta': { 'violations_total': int, 'generated_at': iso_ts, 'data_source': 'logger|replay' }
}
```

## Основные графики (Phase 1)
1. Heatmap внутренних состояний
   - Ось X: шаги (0..N-1)
   - Ось Y: переменные (фиксированный порядок)
   - Матрица значений: `values[var][step]`
   - Цветовая шкала: непрерывный градиент 0 (глубокий сине‑фиолетовый) → 1 (яркий золотисто‑зелёный). Цветовая карта по умолчанию `viridis` (доступна для дальтонизма); опционально `cividis`.
   - Отсутствующие значения (None) → hatch/штриховка или серый (#888888) с альфой 0.3.

2. Overlay маркеров нарушений (на heatmap)
   - Для каждой violation: символ (красный ◼ или ✕) в клетке (var = ключ, step = индекс), если ключ отсутствует в `values` — размещать в отдельной строке «other» (опционально).
   - Tooltip (Phase 2) или подпись в legend: `key:rule`.

3. Линейный график дельт (stacked / small multiples)
   - Отдельный subplot: по оси X шаги, по Y delta.
   - Для стабильности шум малых дельт (<0.005 абсолют) можно не отображать (threshold фильтр). Тонкие полу‑прозрачные линии + точка при |delta| ≥ threshold.

4. (Опционально в Phase 1, включаем флагом) Линии новизны и доверия
   - Если события содержат `deltas['trust']` и в `scenario.step` есть дополнительная метрика `novelty` (будет добавлена позже) — рисуем вторую ось Y.

## Цветовые и доступные параметры
- Основная colormap: `viridis`.
- Маркеры нарушений: (#d62728) красный.
- Delta позитив >0: зелёный (#2ca02c), Delta негатив <0: оранжево‑красный (#ff7f0e).
- Фон фигуры светло‑серый (#f7f7f7) для контраста.

## Обработка краевых случаев
| Ситуация | Стратегия |
|----------|-----------|
| Нет событий `scenario.step` | Возврат пустого объекта + предупреждение, heatmap не строится |
| Шаг частично отсутствует (некоторый var) | Заполнить None; визуально серый блок |
| Нет violations | Не рисовать слой нарушений |
| >20 шагов | Автоматически уменьшить ширину клеток и ротировать подписи X на 45° |
| >50 шагов | (Phase 2) сглаживание / downsample stride=2 для dельт |

## CLI (планируемый интерфейс)
`python -m scripts.visualize.scenario_heatmap --jsonl logs/scenarios/trust_recovery_basic.jsonl --out out/vis/trust_basic`

Опции:
```
--jsonl <path>            # путь к файлу структурных событий
--scenario-file <path>    # fallback: JSON сценария (если нет jsonl) для replay
--no-delta                # не строить subplot дельт
--cmap viridis|cividis    # выбор палитры
--width 1200 --height 600 # размеры в пикселях (перевод в inches = /100)
```

Выходы:
```
<out>_heatmap.png
<out>_deltas.png (если включено)
<out>_combined.png (сборка плиткой — Phase 2)
<out>_data.json (ScenarioVisualizationData сериализованный)
```

## Псевдокод построения heatmap
```python
def build_heatmap(data):
    import numpy as np, matplotlib.pyplot as plt
    vars = data['variables']
    steps = data['steps']
    mat = np.full((len(vars), steps), np.nan)
    for r, var in enumerate(vars):
        series = data['values'].get(var, [])
        for c in range(min(len(series), steps)):
            v = series[c]
            if v is not None:
                mat[r, c] = float(v)
    fig, ax = plt.subplots(figsize=(max(6, steps*0.4), 2 + 0.4*len(vars)))
    im = ax.imshow(mat, vmin=0, vmax=1, cmap='viridis', aspect='auto')
    # Missing values overlay (hatch) — iterate through mat where np.isnan
    for r in range(mat.shape[0]):
        for c in range(mat.shape[1]):
            if np.isnan(mat[r,c]):
                ax.add_patch(plt.Rectangle((c-0.5, r-0.5), 1,1, fill=True, color='#888888', alpha=0.3))
    # Violations
    for v in data['violations']:
        if v['key'] in vars and 0 <= v['step'] < steps:
            rr = vars.index(v['key'])
            cc = v['step']
            ax.text(cc, rr, '✕', ha='center', va='center', color='#d62728', fontsize=10, fontweight='bold')
    ax.set_xticks(range(steps))
    ax.set_xticklabels(range(steps), rotation=45 if steps > 10 else 0)
    ax.set_yticks(range(len(vars)))
    ax.set_yticklabels(vars)
    fig.colorbar(im, ax=ax, label='Value (0..1)')
    return fig
```

## Минимальный контракт для тестов визуализации
Тест `tests/test_visualization_spec.py` (позже):
- Генерирует synthetic `ScenarioVisualizationData` с 5 шагами и известными значениями.
- Проверяет: размер матрицы, корректная нормализация (0..1), корректное количество violation маркеров.
- Smoke: функция build_heatmap возвращает фигуру, которую можно сохранить без исключений.

## Ограничения Phase 1
- Нет интерактивности (hover, tooltips) — добавится через plotly в Phase 2.
- Нет агрегации нескольких сценариев в один обзорный heatmap.
- Нет автоматического сохранения в HTML.

## Расширения (Phase 2+)
| Feature | Описание |
|---------|----------|
| Multi-scenario matrix | Столбцы группируются по сценарию, унифицированная шкала |
| Intent overlay | Цветовая рамка клетки по intent (praise/threat/...) |
| Rolling novelty/curiosity lines | Второй график синхронизированный со steps |
| Animation (gif) | Пошаговое раскрытие изменений state |
| Export CSV | Экспорт плоской таблицы (scenario,var,step,value,delta,violation_flag) |
| Colorblind palettes | Автоматический выбор палитры по env флагу |

## Acceptance Criteria (Task 27)
1. Настоящий документ принят в репозиторий.
2. Определён чёткий контракт `ScenarioVisualizationData`.
3. Описан CLI интерфейс будущего скрипта.
4. Описаны правила цветовой схемы и поведение при пропущенных данных.
5. Задан псевдокод heatmap построителя.

## Риски и смягчения
| Риск | Смягчение |
|------|-----------|
| Изменение формата событий ломает визуализатор | Централизованный конвертер event→data; версия в meta (добавить `format_version=1`) |
| Большое число шагов >200 перегружает heatmap | В будущем формат сглаживания + интерактивный zoom (Phase 2) |
| Отсутствие logger (только replay) теряет факт нарушений с ранних версий | При replay violations = пусто + флаг в meta |

## Следующие шаги реализации
1. Создать `scripts/visualize/scenario_heatmap.py` (Phase 1.1) — конвертер JSONL → PNG.
2. Добавить smoke-тест построения synthetic heatmap.
3. Интегрировать в README раздел «Визуализация сценариев» (ссылку на этот документ).

---
Документ завершает задачу «Visualization spec» (Task 27 Phase 1). Реализация кода — отдельный малый шаг после подтверждения.
