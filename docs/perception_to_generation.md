# Perception → State Update → Generation Path (Architecture Overview)

```mermaid
graph TD;
  A[User / Environment Input] --> B[Perception Layer];
  B --> C[Memory Pipeline\n(TF-IDF + Semantic Fallback)];
  B --> D[Sentiment Port];
  B --> E[Surprisal Service];
  C --> F[State Update Core];
  D --> F;
  E --> F;
  F --> G[Intrinsic Reward Module];
  F --> H[Mapping (v1/v2)];
  G --> H;
  H --> I[Backend Generation Parameters];
  I --> J[LLM Backend (Saiga/Transformers)];
  J --> K[Response Post-process];
  K --> L[Unified Metrics Emitter];
  F --> L;
  E --> L;
  D --> L;
  C --> L;
```

## Flow Description
1. Perception Layer нормализует вход (текст пользователя, описания мира) и маршрутизирует в подсистемы.
2. Memory Pipeline вычисляет novelty (TF-IDF → Semantic → provider fallback) и обновляет внутренние представления.
3. Sentiment Port предоставляет нормализованный sentiment [-1,1] через rule-based или HF адаптер.
4. Surprisal Service стандартизует surprise из разных бэкендов.
5. State Update Core объединяет novelty, sentiment, surprise, prediction_error и динамические параметры (decays, gains) для обновления trust/valence/curiosity/mood/arousal.
6. Intrinsic Reward Module формирует сигнал внутр. мотивации (reward_trace) для будущих политик.
7. Mapping (v1/v2) преобразует состояние в параметры генерации (temperature, top_p, top_k…). Версия контролируется фич-флагом.
8. LLM Backend генерирует ответ; пост-обработка очищает и нормализует вывод.
9. Unified Metrics Emitter фиксирует единый snapshot (до/после шага) для аналитики и регрессий.

## Extension Points
- Feature Flags: включение semantic embeddings, выбор mapping версии, HF sentiment.
- Ports: SentimentPort, SurprisePort (в разработке) обеспечивают заменяемость реализаций.
- Research Hooks: адаптивные пороги novelty, расширенный intrinsic reward.

## Invariants
- Все нормализованные скалярные состояния должны оставаться в [0,1].
- Fail-soft: любая подсистема при ошибке возвращает нейтральное значение и логирует событие.
- Единый формат метрик для сквозной корреляции и визуализаций.

_Generated 2025-10-11._
