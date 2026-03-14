# T-MEMORY-010: Sparse Graph Memory

**Задача**: Реализация разреженной матрицы связей для Internal World  
**Приоритет**: MEDIUM (оптимизация производительности)  
**Оценка**: 2 недели (Phase 1 + Phase 2)  
**Зависимости**: T-MEMORY-004 (MemoryCoordinator)  
**Статус**: PROPOSAL

---

## Цель

Ускорить поиск связанных воспоминаний в Internal World с **O(N) до O(k)** используя разреженную матрицу смежности (sparse adjacency matrix).

---

## Проблема

### Текущая реализация

```python
# src/core/internal_world.py
class TrajectoryTracker:
    def find_nearby(self, point_id):
        nearby = []
        target = self.get_point_by_id(point_id)
        
        # ❌ O(N) - проверяем ВСЕ точки!
        for p in self.points:
            dist = np.linalg.norm(p.embedding - target.embedding)
            if dist < threshold:
                nearby.append(p)
        
        return nearby
```

**Узкие места**:
- Линейная сложность O(N) для каждого поиска
- Избыточное хранение: все точки в памяти
- Нет явных связей между семантически близкими точками

### Метрики baseline

```
N = 1000 точек
Поиск 10 соседей: 45 ms
Память: 8 MB (если хранить dense matrix)
```

---

## Решение

### Архитектура

```python
from scipy.sparse import csr_matrix

class GraphMemory:
    """Sparse graph of memory connections."""
    
    def __init__(self, k_neighbors: int = 10):
        self.k_neighbors = k_neighbors
        self.adjacency: Optional[csr_matrix] = None
        self.embeddings: List[np.ndarray] = []
        self.memory_ids: List[str] = []
        self._needs_rebuild = True
    
    def add_memory(self, memory_id: str, embedding: np.ndarray) -> None:
        """Add memory to graph."""
        self.embeddings.append(embedding)
        self.memory_ids.append(memory_id)
        self._needs_rebuild = True
    
    def build_graph(self) -> None:
        """Build sparse adjacency matrix with k-NN."""
        n = len(self.embeddings)
        rows, cols, data = [], [], []
        
        for i, emb_i in enumerate(self.embeddings):
            # Find k nearest neighbors
            distances = []
            for j, emb_j in enumerate(self.embeddings):
                if i != j:
                    dist = np.linalg.norm(emb_i - emb_j)
                    distances.append((j, dist))
            
            # Keep only k nearest
            distances.sort(key=lambda x: x[1])
            for j, dist in distances[:self.k_neighbors]:
                weight = 1.0 / (1.0 + dist)
                rows.append(i)
                cols.append(j)
                data.append(weight)
        
        self.adjacency = csr_matrix((data, (rows, cols)), shape=(n, n))
        self._needs_rebuild = False
    
    def get_neighbors(self, memory_id: str, max_neighbors: Optional[int] = None) -> List[Tuple[str, float]]:
        """Get connected memories (O(k) not O(N)!)."""
        if self._needs_rebuild:
            self.build_graph()
        
        idx = self.memory_ids.index(memory_id)
        row = self.adjacency.getrow(idx)
        neighbor_indices = row.nonzero()[1]
        weights = row.data
        
        neighbors = [(self.memory_ids[i], w) for i, w in zip(neighbor_indices, weights)]
        neighbors.sort(key=lambda x: x[1], reverse=True)
        
        if max_neighbors:
            neighbors = neighbors[:max_neighbors]
        
        return neighbors
```

### Интеграция с TrajectoryTracker

```python
# src/core/internal_world.py
class TrajectoryTracker:
    def __init__(self, pca_fix_at: int = 50):
        self.points: List[MemoryPoint] = []
        self.graph = GraphMemory(k_neighbors=10)  # ← НОВОЕ!
    
    def add_point(self, topic_text: str, embedding: np.ndarray, metadata: Optional[Dict] = None):
        point = MemoryPoint(...)
        self.points.append(point)
        
        # Добавляем в граф
        self.graph.add_memory(point.point_id, embedding)
        
        return point
    
    def find_nearby(self, point_id: str) -> List[MemoryPoint]:
        # ✅ O(k) вместо O(N)!
        neighbor_ids = self.graph.get_neighbors(point_id, max_neighbors=10)
        return [self.get_point_by_id(nid) for nid, _ in neighbor_ids]
```

---

## Технические детали

### Формат sparse matrix (CSR)

```python
# Compressed Sparse Row format
adjacency = csr_matrix((data, (rows, cols)), shape=(n, n))

# Пример:
# 3 точки, k=2 соседа
rows = [0, 0, 1, 1, 2, 2]  # Индексы строк
cols = [1, 2, 0, 2, 0, 1]  # Индексы столбцов
data = [0.9, 0.7, 0.9, 0.8, 0.7, 0.8]  # Веса связей

# Матрица:
#     0    1    2
# 0 [0.0, 0.9, 0.7]
# 1 [0.9, 0.0, 0.8]
# 2 [0.7, 0.8, 0.0]

# Хранится как:
# data = [0.9, 0.7, 0.9, 0.8, 0.7, 0.8]  (6 значений)
# Вместо 9 ячеек (3×3)
```

### Вычисление весов связей

```python
# Вес = обратное расстояние (ближе = сильнее связь)
weight = 1.0 / (1.0 + distance)

# Примеры:
# distance = 0.0 → weight = 1.0 (идентичные)
# distance = 1.0 → weight = 0.5 (средняя близость)
# distance = 9.0 → weight = 0.1 (далёкие)
```

### Инкрементальное обновление

```python
def add_memory_incremental(self, memory_id: str, embedding: np.ndarray) -> None:
    """Add memory without full rebuild."""
    n = len(self.memory_ids)
    
    # Find k nearest to new point
    distances = []
    for i, emb in enumerate(self.embeddings):
        dist = np.linalg.norm(embedding - emb)
        distances.append((i, dist))
    
    distances.sort(key=lambda x: x[1])
    neighbors = distances[:self.k_neighbors]
    
    # Expand matrix by 1 row/col
    self.adjacency = self._expand_matrix(self.adjacency, n+1)
    
    # Add new row
    for j, dist in neighbors:
        weight = 1.0 / (1.0 + dist)
        self.adjacency[n, j] = weight
        self.adjacency[j, n] = weight  # Symmetric
    
    self.embeddings.append(embedding)
    self.memory_ids.append(memory_id)
```

---

## API

### GraphMemory

```python
class GraphMemory:
    def __init__(self, k_neighbors: int = 10):
        """
        Args:
            k_neighbors: Number of nearest neighbors per node
        """
        pass
    
    def add_memory(self, memory_id: str, embedding: np.ndarray) -> None:
        """Add memory to graph.
        
        Args:
            memory_id: Unique identifier
            embedding: Vector representation
        """
        pass
    
    def build_graph(self) -> None:
        """Build sparse adjacency matrix with k-NN.
        
        Complexity: O(N² × d) where d = embedding dimension
        Memory: O(N × k) instead of O(N²)
        """
        pass
    
    def get_neighbors(self, memory_id: str, max_neighbors: Optional[int] = None) -> List[Tuple[str, float]]:
        """Get connected memories with weights.
        
        Args:
            memory_id: Query memory
            max_neighbors: Limit results (default: all k)
            
        Returns:
            List of (neighbor_id, weight) sorted by weight descending
            
        Complexity: O(k) not O(N)!
        """
        pass
    
    def get_path(self, from_id: str, to_id: str, max_depth: int = 10) -> Optional[List[str]]:
        """Find shortest path between memories using BFS.
        
        Args:
            from_id: Start memory
            to_id: Target memory
            max_depth: Maximum path length
            
        Returns:
            List of memory IDs forming path, or None if no path
            
        Example:
            path = graph.get_path("mem_1", "mem_10")
            # → ["mem_1", "mem_5", "mem_8", "mem_10"]
        """
        pass
    
    def find_clusters(self, min_size: int = 3) -> List[List[str]]:
        """Find connected components (clusters) in graph.
        
        Args:
            min_size: Minimum cluster size
            
        Returns:
            List of clusters (each cluster = list of memory IDs)
            
        Example:
            clusters = graph.find_clusters()
            # → [["mem_1", "mem_2", "mem_3"], ["mem_10", "mem_11"]]
        """
        pass
    
    def get_central_nodes(self, top_k: int = 5) -> List[Tuple[str, float]]:
        """Find most connected memories (degree centrality).
        
        Args:
            top_k: Number of top nodes
            
        Returns:
            List of (memory_id, centrality_score)
            
        Example:
            central = graph.get_central_nodes(top_k=3)
            # → [("mem_5", 0.95), ("mem_1", 0.87), ("mem_10", 0.82)]
        """
        pass
    
    def get_memory_stats(self) -> dict:
        """Return graph statistics.
        
        Returns:
            {
                "nodes": int,
                "edges": int,
                "sparsity": float,  # 1.0 - (edges / total_possible)
                "avg_degree": float,
                "memory_saved_kb": float
            }
        """
        pass
```

---

## Тесты

### Unit тесты (10 тестов)

```python
# tests/test_graph_memory.py

def test_add_memory():
    """Add single memory to graph."""
    graph = GraphMemory(k_neighbors=5)
    graph.add_memory("mem_1", np.random.rand(128))
    assert len(graph.memory_ids) == 1

def test_build_graph_small():
    """Build graph for 10 memories."""
    graph = GraphMemory(k_neighbors=3)
    for i in range(10):
        graph.add_memory(f"mem_{i}", np.random.rand(128))
    
    graph.build_graph()
    
    assert graph.adjacency is not None
    assert graph.adjacency.shape == (10, 10)
    # Each node has at most k neighbors
    assert graph.adjacency.nnz <= 10 * 3

def test_build_graph_large():
    """Build graph for 1000 memories."""
    graph = GraphMemory(k_neighbors=10)
    for i in range(1000):
        graph.add_memory(f"mem_{i}", np.random.rand(128))
    
    start = time.time()
    graph.build_graph()
    duration = time.time() - start
    
    assert duration < 5.0  # < 5 seconds
    assert graph.adjacency.nnz == 1000 * 10

def test_get_neighbors():
    """Get k nearest neighbors."""
    graph = GraphMemory(k_neighbors=5)
    
    # Add 10 memories
    embeddings = [np.random.rand(128) for _ in range(10)]
    for i, emb in enumerate(embeddings):
        graph.add_memory(f"mem_{i}", emb)
    
    graph.build_graph()
    
    neighbors = graph.get_neighbors("mem_0")
    
    assert len(neighbors) == 5
    assert all(isinstance(nid, str) for nid, _ in neighbors)
    assert all(0.0 <= w <= 1.0 for _, w in neighbors)
    # Sorted by weight descending
    weights = [w for _, w in neighbors]
    assert weights == sorted(weights, reverse=True)

def test_get_neighbors_empty():
    """Get neighbors from empty graph."""
    graph = GraphMemory()
    neighbors = graph.get_neighbors("nonexistent")
    assert neighbors == []

def test_sparsity():
    """Verify matrix is sparse."""
    graph = GraphMemory(k_neighbors=10)
    
    for i in range(100):
        graph.add_memory(f"mem_{i}", np.random.rand(128))
    
    graph.build_graph()
    
    stats = graph.get_memory_stats()
    
    # Sparsity should be high (close to 1.0)
    assert stats["sparsity"] > 0.9
    # Edges = N × k
    assert stats["edges"] == 100 * 10

def test_memory_usage():
    """Sparse uses less memory than dense."""
    graph = GraphMemory(k_neighbors=10)
    
    for i in range(1000):
        graph.add_memory(f"mem_{i}", np.random.rand(128))
    
    graph.build_graph()
    
    # Sparse: ~10K values × 8 bytes = 80 KB
    sparse_size = graph.adjacency.data.nbytes / 1024
    
    # Dense: 1M values × 8 bytes = 8 MB
    dense_size = 1000 * 1000 * 8 / 1024
    
    assert sparse_size < 100  # < 100 KB
    assert sparse_size < dense_size / 50  # At least 50x smaller

def test_performance():
    """Sparse is faster than dense."""
    graph = GraphMemory(k_neighbors=10)
    
    for i in range(1000):
        graph.add_memory(f"mem_{i}", np.random.rand(128))
    
    graph.build_graph()
    
    # Measure get_neighbors time
    start = time.time()
    for _ in range(100):
        graph.get_neighbors("mem_0")
    duration = time.time() - start
    
    # Should be < 10 ms per query
    assert duration / 100 < 0.01

def test_incremental_update():
    """Add memory without full rebuild."""
    graph = GraphMemory(k_neighbors=5)
    
    # Add initial memories
    for i in range(10):
        graph.add_memory(f"mem_{i}", np.random.rand(128))
    
    graph.build_graph()
    initial_edges = graph.adjacency.nnz
    
    # Add one more incrementally
    graph.add_memory_incremental("mem_10", np.random.rand(128))
    
    # Should have k more edges (bidirectional)
    assert graph.adjacency.nnz == initial_edges + 5 * 2

def test_consistency():
    """Graph is consistent with embeddings."""
    graph = GraphMemory(k_neighbors=3)
    
    embeddings = [np.random.rand(128) for _ in range(5)]
    for i, emb in enumerate(embeddings):
        graph.add_memory(f"mem_{i}", emb)
    
    graph.build_graph()
    
    # Check that neighbors are actually close
    neighbors = graph.get_neighbors("mem_0")
    
    for nid, weight in neighbors:
        idx = graph.memory_ids.index(nid)
        dist = np.linalg.norm(embeddings[0] - embeddings[idx])
        expected_weight = 1.0 / (1.0 + dist)
        
        assert abs(weight - expected_weight) < 0.01
```

### Integration тесты (5 тестов)

```python
# tests/test_graph_memory_integration.py

def test_trajectory_integration():
    """GraphMemory integrated with TrajectoryTracker."""
    tracker = TrajectoryTracker()
    
    # Add 20 points
    for i in range(20):
        embedding = np.random.rand(128)
        tracker.add_point(f"topic_{i}", embedding)
    
    # Find nearby using graph
    nearby = tracker.find_nearby("p0")
    
    assert len(nearby) <= 10
    assert all(isinstance(p, MemoryPoint) for p in nearby)

def test_memory_coordinator_sync():
    """GraphMemory synced via MemoryCoordinator."""
    coordinator = MemoryCoordinator()
    
    # Add experience
    mem_id, point = coordinator.add_experience(
        text="Test memory",
        embedding=np.random.rand(128),
        state={"arousal": 0.5}
    )
    
    # Check all systems synced
    assert mem_id in coordinator.memory.memory_ids
    assert point.point_id in coordinator.trajectory.graph.memory_ids

def test_path_finding():
    """Find path between memories."""
    graph = GraphMemory(k_neighbors=5)
    
    # Create chain: 0 → 1 → 2 → 3
    embeddings = [np.array([i, 0]) for i in range(4)]
    for i, emb in enumerate(embeddings):
        graph.add_memory(f"mem_{i}", emb)
    
    graph.build_graph()
    
    path = graph.get_path("mem_0", "mem_3")
    
    assert path is not None
    assert path[0] == "mem_0"
    assert path[-1] == "mem_3"
    assert len(path) <= 4

def test_clustering():
    """Find memory clusters."""
    graph = GraphMemory(k_neighbors=3)
    
    # Create 2 clusters
    # Cluster 1: embeddings near [0, 0]
    for i in range(5):
        graph.add_memory(f"c1_{i}", np.random.rand(2) * 0.1)
    
    # Cluster 2: embeddings near [10, 10]
    for i in range(5):
        graph.add_memory(f"c2_{i}", np.random.rand(2) * 0.1 + 10)
    
    graph.build_graph()
    
    clusters = graph.find_clusters(min_size=3)
    
    assert len(clusters) == 2
    assert all(len(c) >= 3 for c in clusters)

def test_central_nodes():
    """Find most connected memories."""
    graph = GraphMemory(k_neighbors=5)
    
    # Create hub: one central node connected to many
    central_emb = np.zeros(128)
    graph.add_memory("hub", central_emb)
    
    # Add 20 nodes near hub
    for i in range(20):
        emb = np.random.rand(128) * 0.1  # Close to hub
        graph.add_memory(f"mem_{i}", emb)
    
    graph.build_graph()
    
    central = graph.get_central_nodes(top_k=3)
    
    # Hub should be most central
    assert central[0][0] == "hub"
    assert central[0][1] > 0.5  # High centrality
```

---

## Метрики успеха

### Phase 1 (MVP)

✅ **Производительность**:
- Поиск соседей: < 5 ms (было 45 ms) → **9x ускорение**
- Build graph: < 100 ms для 1000 точек
- Память: < 100 KB (было 8 MB) → **80x экономия**

✅ **Качество**:
- 10 unit тестов (100% зелёные)
- Sparsity > 0.9 для N > 100
- Consistency check passed

✅ **Интеграция**:
- TrajectoryTracker использует GraphMemory
- Обратная совместимость (опциональный флаг)

### Phase 2 (Advanced)

✅ **Функциональность**:
- Path finding работает
- Clustering работает
- Centrality работает

✅ **Производительность**:
- Path finding: < 10 ms
- Clustering: < 50 ms
- Incremental update: < 1 ms

✅ **Качество**:
- 15 integration тестов (100% зелёные)
- Benchmark suite

---

## Конфигурация

```python
# config.py

# === GraphMemory Settings ===

# Enable sparse graph memory
GRAPH_MEMORY_ENABLE = True

# Number of nearest neighbors per node
GRAPH_MEMORY_K_NEIGHBORS = 10

# Rebuild graph after N changes (0 = always rebuild)
GRAPH_MEMORY_REBUILD_THRESHOLD = 100

# Use incremental updates (faster but less accurate)
GRAPH_MEMORY_INCREMENTAL = True

# === Performance Tuning ===

# Use Numba JIT compilation (requires numba)
GRAPH_MEMORY_USE_NUMBA = False

# LRU cache size for get_neighbors()
GRAPH_MEMORY_CACHE_SIZE = 1000

# Maximum graph size (nodes)
GRAPH_MEMORY_MAX_NODES = 10000
```

---

## Зависимости

### Новые

```bash
# requirements.txt
scipy>=1.7.0  # Sparse matrices
```

### Опциональные

```bash
# requirements-optional.txt
numba>=0.54.0  # JIT compilation (5x speedup)
```

---

## Миграция

### Обратная совместимость

```python
# Старый код продолжит работать
tracker = TrajectoryTracker()
tracker.add_point("topic", embedding)
nearby = tracker.find_nearby("p0")  # Работает как раньше

# Новый код использует граф автоматически
# (если GRAPH_MEMORY_ENABLE = True)
```

### Миграция данных

```python
# Нет миграции! GraphMemory строится on-the-fly
# из существующих embeddings в TrajectoryTracker
```

---

## Риски

| Риск | Вероятность | Влияние | Митигация |
|------|-------------|---------|-----------|
| Rebuild overhead | Средняя | Средний | Инкрементальное обновление |
| Memory overhead (индексы) | Низкая | Низкий | Мониторинг, лимиты |
| Scipy dependency | Низкая | Низкий | Scipy уже используется |
| k-NN не оптимален | Средняя | Низкий | Настраиваемый k |

---

## Альтернативы

### Рассмотрены и отклонены

1. **FAISS** — избыточен для < 10K точек
2. **Annoy** — нет графовых операций
3. **NetworkX** — медленнее scipy.sparse

### Выбрано

**scipy.sparse** — оптимальный баланс простоты и производительности.

---

## Roadmap

### Week 1: MVP

- [ ] День 1-2: Создать `GraphMemory` класс
- [ ] День 3: Реализовать `build_graph()`
- [ ] День 4: Реализовать `get_neighbors()`
- [ ] День 5: Интегрировать в `TrajectoryTracker`
- [ ] День 6-7: Написать 10 unit тестов

### Week 2: Advanced

- [ ] День 1: Реализовать `get_path()` (BFS)
- [ ] День 2: Реализовать `find_clusters()`
- [ ] День 3: Реализовать `get_central_nodes()`
- [ ] День 4: Инкрементальное обновление
- [ ] День 5-7: Написать 15 integration тестов

---

## Критерии приёмки

✅ **Функциональность**:
- GraphMemory API реализован полностью
- Интеграция с TrajectoryTracker работает
- Все методы (neighbors, path, clusters, centrality) работают

✅ **Производительность**:
- Поиск соседей < 5 ms
- Build graph < 100 ms (1000 точек)
- Память < 100 KB (1000 точек)

✅ **Качество**:
- 25 тестов (100% зелёные)
- Code coverage > 90%
- Документация полная

✅ **Интеграция**:
- Обратная совместимость
- Конфигурируемость (флаги)
- Логирование и метрики

---

## Ссылки

- **Документация**: `docs/SPARSE_MEMORY_ARCHITECTURE.md`
- **Код**: `src/core/graph_memory.py` (будет создан)
- **Тесты**: `tests/test_graph_memory.py` (будет создан)
- **Зависимости**: T-MEMORY-004 (MemoryCoordinator)
