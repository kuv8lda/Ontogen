## Multilayer Decay Model (Experimental)

Цель: отделить быстрые реактивные колебания (fast) от медленного тона / базовой линии (slow) для `trust` и `valence`, а также ввести пассивное затухание `curiosity` и явный decay для `arousal`.

### Слои
- `trust_fast`, `valence_fast` — мгновенная реакция на surprise, intent, sentiment.
- `trust_slow`, `valence_slow` — экспоненциальное сглаживание fast-компонент (baseline).
- Публичные значения: `trust = alpha_fast * trust_fast + (1 - alpha_fast) * trust_slow` (аналогично для valence).
- `mood` может рассматриваться как ещё более «глубокий» слой для аффекта (slow сглаживание valence; оставлено как есть).

### Формулы обновления
1. Fast update (шаг ограничен):
   $$trust_{fast} = clamp(trust_{fast} + \Delta_{trust}^{fast})$$
   $$valence_{fast} = clamp(valence_{fast} + \Delta_{valence}^{fast})$$
2. Slow smoothing:
   $$trust_{slow} = trust_{slow} * d_{slow} + trust_{fast} * (1 - d_{slow})$$
   $$valence_{slow} = valence_{slow} * d_{slow} + valence_{fast} * (1 - d_{slow})$$
3. Projection:
   $$trust = clamp(\alpha_{trust} * trust_{fast} + (1 - \alpha_{trust}) * trust_{slow})$$
   $$valence = clamp(\alpha_{val} * valence_{fast} + (1 - \alpha_{val}) * valence_{slow})$$

### Curiosity
Перед добавлением новых влияний применяется:
$$curiosity = curiosity * c_{decay}$$
Затем добавляются novelty / valence / prediction_error влияния (в `_apply_dynamics`). Второй прежний линейный прирост novelty (post-block) отключается, если заданы флаги мултислоя и `DISABLE_SECOND_NOVELTY_GAIN=1`.

### Arousal
Применяется экспоненциальный decay `EMOTION_DECAY_FAST` перед вычислением прироста от surprise.

### Интеграция буфера (trust/valence buffer)
При включённом буфере и мультислое `d_trust` / `d_valence` накапливаются в `*_slow` слоях, затем пересчитывается публичный blend. Это делает буфер источником смещения baseline, а не прямым изменением колеблющегося fast компонента.

### Env-флаги
| Флаг | Назначение | Значение по умолчанию |
|------|------------|-----------------------|
| ONT_MULTILAYER_DECAY_ENABLE | Включить модель | 1 |
| ONT_TRUST_FAST_ALPHA | Доля fast в итоговом trust | 0.4 |
| ONT_VALENCE_FAST_ALPHA | Доля fast в итоговом valence | 0.35 |
| ONT_TRUST_SLOW_DECAY | Decay slow trust (≈0.99..) | 0.995 |
| ONT_VALENCE_SLOW_DECAY | Decay slow valence | 0.995 |
| ONT_CURIOSITY_DECAY | Пассивный decay curiosity | 0.985 |
| ONT_DISABLE_SECOND_NOVELTY_GAIN | Убрать дублирующий прирост curiosity | 1 |

### Инварианты / гарантии
- Все публичные состояния остаются в [0,1] (финальный clamp).
- При отключении мультислоя поведение возвращается к прежней однослойной схеме.
- Медленный слой всегда ближе к долгосрочному среднему, чем fast к краткосрочным шипам.

### Потенциальные дальнейшие шаги
1. Вывести отдельную метрику `metrics.trust_valence.layers` (fast, slow, blended) для анализа сходимости.
2. Оптимизировать decay буфера (перейти к глобальному коэффициенту вместо O(n) умножения значений deque).
3. Ввести адаптивный пересчёт alpha в зависимости от волатильности fast.

### Риски
- Слишком малый decay может сделать slow почти статичным и замедлить адаптацию.
- Слишком высокая alpha приведёт к визуально «дёрганому» поведению (fast leakage).
- Декаплинг mood и valence может потребовать тюнинга если valence_fast станет шумным.

### Минимальная проверка
Запустить `pytest -k multilayer_decay` и убедиться что все тесты (файл `tests/test_multilayer_decay.py`) проходят.
