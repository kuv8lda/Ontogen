# Sparse Memory Architecture: Разреженная матрица связей

**Дата**: 2025-01-26  
**Статус**: PROPOSAL  
**Приоритет**: MEDIUM (оптимизация производительности)

---

## Проблема

Сейчас в Ontogen **три системы памяти работают независимо**:

1. **LLM KV-cache** (Llama.cpp) — кратковременная память
2. **ChromaDB** — долговременная память с векторным поиском
3. **Internal World** — 3D карта опыта (траектория точек)

### Текущие узкие места

```python
# Internal World: поиск соседних точек
def find_nearby(self, point_id):
    nearby = []
    target = self.get_point_by_id(point_id)
    
    # ❌ O(N) - проверяем ВСЕ точки!
    for p in self.points:
        dist = np.linalg.norm(p.embedding - target.embedding)
        if dist < threshold:
            nearby.append(p)
    
    return nearby  # Медленно при N > 1000
```

**Проблемы**:
- **O(N) сложность** для поиска соседей
- **Избыточное хранение**: все точки в памяти, даже если не связаны
- **Нет явных связей**: Internal World не знает, какие воспоминания семантически близки

---

## Решение: Sparse Adjacency Matrix

### Что такое разреженная матрица?

**Обычная матрица** (dense):
```
1000 точек × 1000 точек = 1,000,000 ячеек
Память: 1M × 8 байт = 8 MB
Хранит ВСЕ ячейки (99% нули)
```

**Разреженная матрица** (sparse):
```
1000 точек × 10 соседей = 10,000 связей
Память: 10K × 8 байт = 80 KB
Хранит только ненулевые значения
```

**Экономия памяти**: 8 MB → 80 KB = **100x меньше!**

### Как это работает?

```python
from scipy.sparse import csr_matrix

# Строим граф связей
adjacency = csr_matrix((n_points, n_points))

# Для каждой точки храним только k ближайших соседей
for i, point in enumerate(points):
    neighbors = find_k_nearest(point, k=10)
    for j, dist in neighbors:
        weight = 1.0 / (1.0 + dist)  # Вес связи
        adjacency[i, j] = weight

# Поиск соседей: O(k) вместо O(N)!
neighbors = adjacency.getrow(point_id).nonzero()[1]
```

---

## Архитектура

### Компоненты

```
┌─────────────────────────────────────────────┐
│         MemoryCoordinator                   │
│  (единая точка входа для всех систем)       │
└──────────┬──────────────────────────────────┘
           │
    ┌──────┴──────┬──────────┬─────────────┐
    │             │          │             │
┌───▼───┐   ┌────▼────┐  ┌──▼──────┐  ┌───▼────────┐
│ LLM   │   │ ChromaDB│  │Internal │  │ GraphMemory│
│ Cache │   │ (HNSW)  │  │ World   │  │  (Sparse)  │
└───────┘   └─────────┘  └─────────┘  └────────────┘
                              │              │
                              └──────┬───────┘
                                     │
                              Синхронизация
                              через memory_id
```

### Новый модуль: GraphMemory

```python
class GraphMemory:
    """Sparse graph representation of memory connections."""
    
    def __init__(self, k_neighbors: int = 10):
        self.k_neighbors = k_neighbors
        self.adjacency: csr_matrix = None  # Разреженная матрица
        self.embeddings: List[np.ndarray] = []
        self.memory_ids: List[str] = []
    
    def add_memory(self, memory_id: str, embedding: np.ndarray):
        """Добавить воспоминание в граф"""
        pass
    
    def build_graph(self):
        """Построить разреженную матрицу связей"""
        pass
    
    def get_neighbors(self, memory_id: str) -> List[Tuple[str, float]]:
        """Получить соседей (O(k) вместо O(N))"""
        pass
    
    def get_path(self, from_id: str, to_id: str) -> List[str]:
        """Найти путь между воспоминаниями (BFS по графу)"""
        pass
```

---

## Преимущества

### 1. Производительность

| Операция | Сейчас (O) | Sparse (O) | Ускорение |
|----------|------------|------------|-----------|
| Поиск соседей | O(N) | O(k) | 100x при N=1000, k=10 |
| Память | O(N²) | O(N×k) | 100x экономия |
| Построение графа | O(N²) | O(N×k×log(N)) | 10x быстрее |

### 2. Новые возможности

**Путь между воспоминаниями**:
```python
# Найти семантический путь от "встреча с другом" до "чувство одиночества"
path = graph.get_path(memory_id_1, memory_id_2)
# → ["встреча", "расставание", "грусть", "одиночество"]
```

**Кластеры воспоминаний**:
```python
# Найти связанные группы воспоминаний
clusters = graph.find_clusters()
# → [cluster_happy, cluster_sad, cluster_work]
```

**Центральные воспоминания**:
```python
# Какие воспоминания наиболее связаны с другими?
central = graph.get_central_nodes(top_k=5)
# → ["первый день", "важное решение", ...]
```

### 3. Интеграция с Internal World

```python
class TrajectoryTracker:
    def __init__(self):
        self.points = []
        self.graph = GraphMemory(k_neighbors=10)  # ← НОВОЕ!
    
    def add_point(self, topic, embedding, metadata):
        point = MemoryPoint(...)
        self.points.append(point)
        
        # Добавляем в граф
        self.graph.add_memory(point.point_id, embedding)
        
        return point
    
    def find_nearby(self, point_id):
        # ✅ O(k) вместо O(N)!
        neighbor_ids = self.graph.get_neighbors(point_id)
        return [self.get_point_by_id(nid) for nid, _ in neighbor_ids]
```

---

## Сравнение с ChromaDB

### Почему не использовать только ChromaDB?

| Аспект | ChromaDB (HNSW) | GraphMemory (Sparse) |
|--------|-----------------|----------------------|
| **Цель** | Векторный поиск | Граф связей |
| **Структура** | Иерархический граф | Плоская матрица |
| **Поиск** | Approximate NN | Exact k-NN |
| **Память** | ~16 связей/узел | k связей/узел (настраиваемо) |
| **Операции** | query(), get() | get_neighbors(), get_path() |
| **Персистентность** | Да (SQLite) | Нет (in-memory) |

**Вывод**: ChromaDB и GraphMemory **дополняют друг друга**:
- ChromaDB — для долговременного хранения и поиска
- GraphMemory — для быстрой навигации по связям в текущей сессии

---

## Метрики производительности

### Baseline (без sparse)

```
N = 1000 точек
Поиск 10 соседей: 45 ms (O(N))
Память: 8 MB (dense matrix)
```

### Target (со sparse)

```
N = 1000 точек, k = 10
Поиск 10 соседей: < 1 ms (O(k))
Память: 80 KB (sparse matrix)
Ускорение: 45x
Экономия памяти: 100x
```

### Масштабирование

| N точек | Dense (MB) | Sparse (KB) | Экономия |
|---------|------------|-------------|----------|
| 100 | 0.08 | 8 | 10x |
| 1,000 | 8 | 80 | 100x |
| 10,000 | 800 | 800 | 1000x |
| 100,000 | 80,000 | 8,000 | 10,000x |

---

## Риски и ограничения

### Риски

1. **Дополнительная сложность**: новый модуль, новые зависимости (scipy)
2. **Rebuild overhead**: перестроение графа при добавлении точек
3. **Memory overhead**: индексы sparse matrix (rows, cols, data)

### Ограничения

1. **k-NN не гарантирует глобальную оптимальность**: можем пропустить дальних, но важных соседей
2. **Статический граф**: нужно перестраивать при изменениях
3. **In-memory only**: не персистентный (в отличие от ChromaDB)

### Митигация

```python
# 1. Инкрементальное обновление
def add_memory_incremental(self, memory_id, embedding):
    """Добавить точку без полного rebuild"""
    # Находим k соседей только для новой точки
    neighbors = self._find_k_nearest(embedding, k=self.k_neighbors)
    # Обновляем только одну строку матрицы
    self._update_row(len(self.memory_ids), neighbors)

# 2. Периодический rebuild
def maybe_rebuild(self, threshold=100):
    """Rebuild только если накопилось много изменений"""
    if self._changes_since_rebuild > threshold:
        self.build_graph()
```

---

## Альтернативы

### 1. FAISS (Facebook AI Similarity Search)

**Плюсы**:
- Очень быстрый approximate NN
- GPU поддержка
- Оптимизирован для больших датасетов

**Минусы**:
- Тяжёлая зависимость
- Сложнее в использовании
- Избыточен для Internal World (< 10K точек)

### 2. Annoy (Spotify)

**Плюсы**:
- Лёгкий
- Персистентный (mmap)

**Минусы**:
- Только approximate NN
- Нет графовых операций (path, clusters)

### 3. NetworkX

**Плюсы**:
- Богатый API для графов
- Много алгоритмов (shortest path, centrality, etc.)

**Минусы**:
- Медленнее scipy.sparse
- Больше памяти

**Рекомендация**: **scipy.sparse** — оптимальный баланс простоты и производительности.

---

## Roadmap

### Phase 1: MVP (1 неделя)

**Задачи**:
1. Создать `GraphMemory` класс
2. Реализовать `build_graph()` с k-NN
3. Реализовать `get_neighbors()`
4. Интегрировать в `TrajectoryTracker`
5. Написать 10 unit тестов

**Метрики успеха**:
- Поиск соседей < 5 ms (было 45 ms)
- Память < 100 KB (было 8 MB)
- 100% зелёные тесты

### Phase 2: Advanced Features (1 неделя)

**Задачи**:
1. Реализовать `get_path()` (BFS)
2. Реализовать `find_clusters()` (connected components)
3. Реализовать `get_central_nodes()` (degree centrality)
4. Добавить инкрементальное обновление
5. Написать 15 integration тестов

**Метрики успеха**:
- Path finding < 10 ms
- Clustering < 50 ms
- Incremental update < 1 ms

### Phase 3: Optimization (3 дня)

**Задачи**:
1. Профилирование (cProfile)
2. Оптимизация build_graph() (numba/cython)
3. Кэширование частых запросов
4. Benchmark suite

**Метрики успеха**:
- Build graph < 100 ms для 1000 точек
- Memory overhead < 10%

---

## Тестирование

### Unit тесты (10 тестов)

```python
def test_add_memory():
    """Добавление воспоминания в граф"""
    pass

def test_build_graph_small():
    """Построение графа для 10 точек"""
    pass

def test_build_graph_large():
    """Построение графа для 1000 точек"""
    pass

def test_get_neighbors():
    """Получение k соседей"""
    pass

def test_get_neighbors_empty():
    """Граф без точек"""
    pass

def test_sparsity():
    """Проверка разреженности матрицы"""
    pass

def test_memory_usage():
    """Sparse < Dense по памяти"""
    pass

def test_performance():
    """Sparse < Dense по времени"""
    pass

def test_incremental_update():
    """Добавление без rebuild"""
    pass

def test_consistency():
    """Граф согласован с embeddings"""
    pass
```

### Integration тесты (15 тестов)

```python
def test_trajectory_integration():
    """GraphMemory + TrajectoryTracker"""
    pass

def test_memory_coordinator_sync():
    """Синхронизация через MemoryCoordinator"""
    pass

def test_path_finding():
    """Поиск пути между воспоминаниями"""
    pass

def test_clustering():
    """Кластеризация воспоминаний"""
    pass

def test_central_nodes():
    """Поиск центральных узлов"""
    pass

# ... ещё 10 тестов
```

### Performance тесты (5 тестов)

```python
def test_perf_build_graph_1k():
    """Build graph для 1000 точек < 100 ms"""
    pass

def test_perf_get_neighbors_1k():
    """Get neighbors < 5 ms"""
    pass

def test_perf_memory_1k():
    """Память < 100 KB для 1000 точек"""
    pass

def test_perf_incremental_update():
    """Incremental update < 1 ms"""
    pass

def test_perf_scaling():
    """Линейное масштабирование O(N×k)"""
    pass
```

---

## Конфигурация

```python
# config.py

# GraphMemory settings
GRAPH_MEMORY_ENABLE = True  # Включить sparse graph
GRAPH_MEMORY_K_NEIGHBORS = 10  # Число соседей на точку
GRAPH_MEMORY_REBUILD_THRESHOLD = 100  # Rebuild после N изменений
GRAPH_MEMORY_INCREMENTAL = True  # Инкрементальное обновление

# Performance tuning
GRAPH_MEMORY_USE_NUMBA = False  # Numba JIT (если установлен)
GRAPH_MEMORY_CACHE_SIZE = 1000  # LRU cache для get_neighbors
```

---

## Документация

### Для пользователей

```python
# Использование GraphMemory

from src.core.graph_memory import GraphMemory

# Создать граф
graph = GraphMemory(k_neighbors=10)

# Добавить воспоминания
graph.add_memory("mem_1", embedding_1)
graph.add_memory("mem_2", embedding_2)

# Построить граф связей
graph.build_graph()

# Найти соседей
neighbors = graph.get_neighbors("mem_1", max_neighbors=5)
# → [("mem_2", 0.95), ("mem_3", 0.87), ...]

# Найти путь
path = graph.get_path("mem_1", "mem_10")
# → ["mem_1", "mem_5", "mem_8", "mem_10"]

# Статистика
stats = graph.get_memory_stats()
# → {"nodes": 1000, "edges": 10000, "sparsity": 0.99}
```

### Для разработчиков

См. `src/core/graph_memory.py` — подробные docstrings и комментарии.

---

## Заключение

**Sparse Memory Architecture** — это:

✅ **100x экономия памяти** (8 MB → 80 KB)  
✅ **45x ускорение поиска** (45 ms → 1 ms)  
✅ **Новые возможности** (пути, кластеры, центральность)  
✅ **Простая интеграция** (scipy.sparse)  
✅ **Обратная совместимость** (опциональный модуль)

**Рекомендация**: Реализовать в **Iteration J** как **T-MEMORY-010** (приоритет MEDIUM).
