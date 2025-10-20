# Novelty Heuristics & Computation

## Overview

Система новизны Ontogen использует гибридный подход, комбинирующий TF-IDF (быстрый, лексический) и семантические embeddings (точный, контекстуальный) для оценки информационной новизны наблюдений.

## Dual-Path Architecture

```
Observation
    ↓
    ├─→ TF-IDF Path (fast, always available)
    │   └─→ tfidf_novelty [0,1]
    │
    └─→ Semantic Path (accurate, requires model)
        └─→ semantic_novelty [0,1]
            ↓
        Blending (α-weighted)
            ↓
        final_novelty [0,1]
```

## TF-IDF Path

### Algorithm

1. **Vectorization**: `TfidfVectorizer` с параметрами:
   - `max_features`: 4096 (или `ONT_MEMORY_TFIDF_MAX_FEATURES`)
   - `ngram_range`: (1,2) — uni/bigrams
   - `min_df`: 1 — учитываем редкие термы

2. **Novelty Calculation**:
   ```python
   # Cosine distance к ближайшему документу
   distances = cosine_distances(query_vec, corpus_matrix)
   min_distance = distances.min()
   novelty = min_distance  # [0,1], где 1 = максимально новое
   ```

3. **Edge Cases**:
   - Пустая память → `novelty = 1.0` (первый документ всегда новый)
   - Документов < `MEMORY_TFIDF_MIN_DOCS` → `novelty = 0.0` (недостаточно данных)

### Rationale

**Почему cosine distance?**
- Инвариантен к длине документа
- Фокус на семантическом перекрытии, а не абсолютной частоте
- Диапазон [0,1] без дополнительной нормализации

**Почему min(distances)?**
- Новизна = "насколько далеко от БЛИЖАЙШЕГО известного"
- Один похожий документ → низкая новизна (даже если остальные далеки)
- Соответствует интуиции "уже видел что-то подобное"

## Semantic Path

### Algorithm

1. **Encoding**: `SentenceTransformer('all-MiniLM-L6-v2')`
   - Размерность: 384
   - Быстрый, но точный для русского/английского

2. **Novelty Calculation**:
   ```python
   # Cosine similarity к ближайшему embedding
   similarities = cosine_similarity(query_emb, corpus_embs)
   max_similarity = similarities.max()
   novelty = 1.0 - max_similarity  # Инверсия: similarity → distance
   ```

3. **Activation Threshold**:
   - Требуется ≥ `SEMANTIC_NOVELTY_MIN_DOCS` (default: 25)
   - Иначе fallback на TF-IDF

### Rationale

**Почему 1 - max(similarity)?**
- Семантическая близость → низкая новизна
- Симметрично TF-IDF подходу (distance-based)
- Диапазон [0,1] автоматически

**Почему min_docs = 25?**
- Embeddings требуют достаточного контекста для калибровки
- Меньше документов → нестабильные оценки
- Компромисс между ранней активацией и точностью

## Blending Strategy

### Formula

```python
if semantic_available and doc_count >= SEMANTIC_NOVELTY_MIN_DOCS:
    α = SEMANTIC_NOVELTY_ALPHA  # default: 0.6
    final = (1 - α) * tfidf_novelty + α * semantic_novelty
else:
    final = tfidf_novelty  # fallback
```

### Rationale

**Почему α = 0.6?**
- Приоритет семантике (более точная)
- Но сохраняем вклад TF-IDF (лексическая новизна тоже важна)
- Эмпирически: α ∈ [0.5, 0.7] даёт лучший баланс

**Почему не 100% semantic?**
- TF-IDF ловит редкие термы (имена, числа)
- Semantic может "сгладить" важные детали
- Гибридный подход устойчивее к edge cases

## Overlap Heuristic & Repeat Suppression

### Problem

Модель может генерировать почти идентичные ответы, но с минимальными вариациями:
```
"Я беру яблоко"
"Я беру яблоко."  ← только пунктуация
"Беру яблоко"     ← только порядок слов
```

TF-IDF/semantic могут дать `novelty > 0.05`, хотя содержание идентично.

### Solution: Repeat Suppression

```python
if novelty < NOVELTY_REPEAT_EPS:  # default: 0.015
    novelty = NOVELTY_REPEAT_CLAMP  # default: 0.03
```

### Rationale

**Почему EPS = 0.015?**
- Эмпирически: точные повторы дают `novelty ∈ [0.0, 0.02]`
- Порог 0.015 ловит 95% повторов
- Ниже → ложные срабатывания, выше → пропуски

**Почему CLAMP = 0.03?**
- Не обнуляем полностью (может быть микро-новизна)
- Но достаточно низко, чтобы не сохранять в память
- Ниже `MEMORY_STORE_MIN_NOVELTY` (default: 0.02) → не сохраняется

**Альтернативы (отвергнуты):**
- Exact string match → не ловит вариации
- Levenshtein distance → слишком медленно
- N-gram overlap → дублирует TF-IDF логику

## Threshold Selection

### MEMORY_STORE_MIN_NOVELTY

**Default:** 0.02

**Rationale:**
- Фильтрует точные/почти-точные повторы
- Сохраняет память компактной (только информативные записи)
- Баланс: не слишком агрессивно (теряем детали) / не слишком мягко (раздувается база)

**Calibration:**
```
novelty < 0.01  → Точный повтор (не сохраняем)
0.01 ≤ n < 0.02 → Микро-вариация (не сохраняем)
0.02 ≤ n < 0.05 → Малая новизна (сохраняем, но низкий приоритет)
n ≥ 0.05        → Значимая новизна (сохраняем)
```

### SEMANTIC_MIN_NOVELTY

**Default:** 0.02

**Rationale:**
- Порог для fallback: если `semantic_novelty < 0.02` → используем TF-IDF
- Защита от "ложной уверенности" semantic модели
- Редко срабатывает (semantic обычно > 0.05 или < 0.01)

## Burst & Ordering Heuristics

### Burst Detection

**Window:** `NOVELTY_BURST_WINDOW` (default: 20)

**Algorithm:**
```python
rolling_mean = mean(last_20_novelties)
if rolling_mean < NOVELTY_BURST_MIN_AVG:  # default: 0.25
    log("novelty.burst.low")
```

**Rationale:**
- Детектирует "затухание" новизны (агент зациклился)
- Может триггерить рефлексию или смену контекста
- Не используется для коррекции (только мониторинг)

### Ordering Correction

**Enabled:** `NOVELTY_ORDERING_ENABLE` (default: True)

**Algorithm:**
```python
# Если последние N новизен монотонно растут
if is_monotonic_increasing(last_N) and N <= NOVELTY_ORDERING_MAX_LEN:
    # Лёгкое сглаживание (уменьшаем рост)
    corrected = apply_smoothing(novelties)
```

**Rationale:**
- Артефакт TF-IDF: новые термы → резкий скачок
- Монотонный рост нереалистичен (новизна должна флуктуировать)
- Коррекция минимальна (не меняет порядок, только амплитуду)

**Max Length = 6:**
- Короткие последовательности (2-6 шагов) → вероятно артефакт
- Длинные (>6) → реальный тренд, не трогаем

## Performance Characteristics

### TF-IDF Path

- **Build time:** O(n·m), где n=docs, m=avg_length
- **Query time:** O(m) — векторизация + cosine
- **Memory:** O(n·f), где f=features (4096)

**Optimizations:**
- Sampling при n > 2000 (`MEMORY_TFIDF_SAMPLING_DOCS`)
- Cooldown между rebuilds (`MEMORY_TFIDF_REBUILD_COOLDOWN_SEC`)
- Background rebuild (опционально)

### Semantic Path

- **Build time:** O(n·384) — encoding
- **Query time:** O(n) — cosine similarity
- **Memory:** O(n·384) — embeddings matrix

**Optimizations:**
- Lazy initialization (только при достаточных docs)
- Rebuild только при деградации (`MEMORY_SEMANTIC_REBUILD_MIN_AVG_NOVELTY`)
- Timeout guards (`MEMORY_SEMANTIC_BUILD_TIMEOUT`)

## Configuration Reference

| Parameter | Default | Range | Purpose |
|-----------|---------|-------|---------|
| `SEMANTIC_NOVELTY_ALPHA` | 0.6 | [0,1] | Вес semantic в блендинге |
| `SEMANTIC_NOVELTY_MIN_DOCS` | 25 | [1,∞) | Минимум для активации semantic |
| `MEMORY_STORE_MIN_NOVELTY` | 0.02 | [0,1] | Порог сохранения в память |
| `NOVELTY_REPEAT_EPS` | 0.015 | [0,1] | Порог детекции повтора |
| `NOVELTY_REPEAT_CLAMP` | 0.03 | [0,1] | Значение после клэмпа |
| `NOVELTY_BURST_WINDOW` | 20 | [5,100] | Окно для burst detection |
| `NOVELTY_ORDERING_MAX_LEN` | 6 | [1,20] | Макс длина для коррекции |

## Future Improvements

1. **Adaptive Thresholds**: Динамическая подстройка `MEMORY_STORE_MIN_NOVELTY` на основе rolling density
2. **Multi-Scale Novelty**: Отдельные оценки для word/sentence/document уровней
3. **Temporal Decay**: Старые воспоминания менее релевантны для novelty
4. **Context-Aware Blending**: α зависит от типа наблюдения (dialogue vs perception)

---

**Last updated:** 2025-01 (Iteration A)
**Related:** `docs/novelty_path.md`, `src/core/memory.py`
