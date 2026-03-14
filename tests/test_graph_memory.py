"""Unit tests for GraphMemory (T-MEMORY-010)."""
import pytest
import numpy as np
import time
from src.core.graph_memory import GraphMemory


def test_add_memory():
    """Add single memory to graph."""
    graph = GraphMemory(k_neighbors=5)
    graph.add_memory("mem_1", np.random.rand(128))
    assert len(graph.memory_ids) == 1
    assert graph._needs_rebuild is True


def test_build_graph_small():
    """Build graph for 10 memories."""
    graph = GraphMemory(k_neighbors=3)
    for i in range(10):
        graph.add_memory(f"mem_{i}", np.random.rand(128))
    
    graph.build_graph()
    
    assert graph.adjacency is not None
    assert graph.adjacency.shape == (10, 10)
    assert graph.adjacency.nnz <= 10 * 3


def test_build_graph_large():
    """Build graph for 1000 memories."""
    graph = GraphMemory(k_neighbors=10)
    for i in range(1000):
        graph.add_memory(f"mem_{i}", np.random.rand(128))
    
    start = time.time()
    graph.build_graph()
    duration = time.time() - start
    
    assert duration < 5.0
    assert graph.adjacency.nnz == 1000 * 10


def test_get_neighbors():
    """Get k nearest neighbors."""
    graph = GraphMemory(k_neighbors=5)
    
    embeddings = [np.random.rand(128) for _ in range(10)]
    for i, emb in enumerate(embeddings):
        graph.add_memory(f"mem_{i}", emb)
    
    graph.build_graph()
    
    neighbors = graph.get_neighbors("mem_0")
    
    assert len(neighbors) == 5
    assert all(isinstance(nid, str) for nid, _ in neighbors)
    assert all(0.0 <= w <= 1.0 for _, w in neighbors)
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
    
    assert stats["sparsity"] >= 0.9
    assert stats["edges"] == 100 * 10


def test_memory_usage():
    """Sparse uses less memory than dense."""
    graph = GraphMemory(k_neighbors=10)
    
    for i in range(1000):
        graph.add_memory(f"mem_{i}", np.random.rand(128))
    
    graph.build_graph()
    
    sparse_size = graph.adjacency.data.nbytes / 1024
    dense_size = 1000 * 1000 * 8 / 1024
    
    assert sparse_size < 100
    assert sparse_size < dense_size / 50


def test_performance():
    """Sparse is faster than dense."""
    graph = GraphMemory(k_neighbors=10)
    
    for i in range(1000):
        graph.add_memory(f"mem_{i}", np.random.rand(128))
    
    graph.build_graph()
    
    start = time.time()
    for _ in range(100):
        graph.get_neighbors("mem_0")
    duration = time.time() - start
    
    assert duration / 100 < 0.01


def test_consistency():
    """Graph is consistent with embeddings."""
    graph = GraphMemory(k_neighbors=3)
    
    embeddings = [np.random.rand(128) for _ in range(5)]
    for i, emb in enumerate(embeddings):
        graph.add_memory(f"mem_{i}", emb)
    
    graph.build_graph()
    
    neighbors = graph.get_neighbors("mem_0")
    
    for nid, weight in neighbors:
        idx = graph.memory_ids.index(nid)
        dist = np.linalg.norm(embeddings[0] - embeddings[idx])
        expected_weight = 1.0 / (1.0 + dist)
        
        assert abs(weight - expected_weight) < 0.01


def test_get_memory_stats():
    """Get graph statistics."""
    graph = GraphMemory(k_neighbors=5)
    
    for i in range(20):
        graph.add_memory(f"mem_{i}", np.random.rand(128))
    
    stats = graph.get_memory_stats()
    
    assert stats["nodes"] == 20
    assert stats["edges"] == 20 * 5
    assert 0.0 <= stats["sparsity"] <= 1.0
    assert stats["avg_degree"] > 0
    assert stats["memory_saved_kb"] > 0
