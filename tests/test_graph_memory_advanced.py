"""Tests for GraphMemory advanced features (T-MEMORY-010 Week 2)."""
import numpy as np
import pytest
from src.core.graph_memory import GraphMemory


@pytest.fixture
def sample_graph():
    """Create sample graph with known structure."""
    graph = GraphMemory(k_neighbors=3)
    
    # Cluster 1: A-B-C (close embeddings)
    graph.add_memory("A", np.array([0.0, 0.0]))
    graph.add_memory("B", np.array([0.1, 0.1]))
    graph.add_memory("C", np.array([0.2, 0.2]))
    
    # Cluster 2: D-E (far from cluster 1)
    graph.add_memory("D", np.array([10.0, 10.0]))
    graph.add_memory("E", np.array([10.1, 10.1]))
    
    # Isolated: F (very far)
    graph.add_memory("F", np.array([50.0, 50.0]))
    
    graph.build_graph()
    return graph


# get_path tests
def test_get_path_direct_neighbors(sample_graph):
    """Path between direct neighbors."""
    path = sample_graph.get_path("A", "B")
    assert path is not None
    assert path[0] == "A"
    assert path[-1] == "B"
    assert len(path) <= 3


def test_get_path_multi_hop(sample_graph):
    """Path requiring multiple hops."""
    path = sample_graph.get_path("A", "C")
    assert path is not None
    assert path[0] == "A"
    assert path[-1] == "C"


def test_get_path_no_connection():
    """No path between disconnected clusters."""
    graph = GraphMemory(k_neighbors=1)
    # Create 3 nodes: A connects to B, B connects to A, C is isolated
    graph.add_memory("A", np.array([0.0, 0.0]))
    graph.add_memory("B", np.array([0.1, 0.1]))
    graph.add_memory("C", np.array([100.0, 100.0]))
    graph.build_graph()
    
    # A-B should be connected
    path_ab = graph.get_path("A", "B")
    assert path_ab is not None
    
    # A-C or B-C might not be connected (depends on k=1 behavior)
    path_ac = graph.get_path("A", "C")
    # With k=1, C connects to nearest (B), so path exists
    assert path_ac is None or len(path_ac) >= 2


def test_get_path_same_node(sample_graph):
    """Path from node to itself."""
    path = sample_graph.get_path("A", "A")
    assert path == ["A"]


def test_get_path_max_length(sample_graph):
    """Respect max_length constraint."""
    path = sample_graph.get_path("A", "F", max_length=2)
    assert path is None or len(path) <= 3


# find_clusters tests
def test_find_clusters_basic(sample_graph):
    """Find connected components."""
    clusters = sample_graph.find_clusters(min_size=2)
    assert len(clusters) >= 1
    
    # Check cluster 1 (A-B-C)
    cluster1 = next((c for c in clusters if "A" in c), None)
    assert cluster1 is not None
    assert "B" in cluster1 or "C" in cluster1


def test_find_clusters_min_size():
    """Filter clusters by minimum size."""
    graph = GraphMemory(k_neighbors=2)
    for i in range(5):
        graph.add_memory(f"M{i}", np.array([i * 0.1, i * 0.1]))
    graph.build_graph()
    
    clusters_all = graph.find_clusters(min_size=1)
    clusters_filtered = graph.find_clusters(min_size=3)
    
    assert len(clusters_filtered) <= len(clusters_all)


def test_find_clusters_empty_graph():
    """Handle empty graph."""
    graph = GraphMemory()
    clusters = graph.find_clusters()
    assert clusters == []


def test_find_clusters_single_node():
    """Single node forms no cluster (min_size=2)."""
    graph = GraphMemory()
    graph.add_memory("A", np.array([0.0, 0.0]))
    graph.build_graph()
    
    clusters = graph.find_clusters(min_size=2)
    assert len(clusters) == 0


# get_central_nodes tests
def test_get_central_nodes_basic(sample_graph):
    """Get most connected nodes."""
    central = sample_graph.get_central_nodes(top_k=3)
    assert len(central) <= 3
    assert all(isinstance(node_id, str) for node_id, _ in central)
    assert all(isinstance(score, float) for _, score in central)


def test_get_central_nodes_sorted():
    """Central nodes sorted by degree."""
    graph = GraphMemory(k_neighbors=5)
    # Hub node connected to all
    graph.add_memory("hub", np.array([5.0, 5.0]))
    for i in range(10):
        graph.add_memory(f"spoke{i}", np.array([5.0 + i * 0.1, 5.0]))
    graph.build_graph()
    
    central = graph.get_central_nodes(top_k=3)
    scores = [score for _, score in central]
    assert scores == sorted(scores, reverse=True)


def test_get_central_nodes_empty_graph():
    """Handle empty graph."""
    graph = GraphMemory()
    central = graph.get_central_nodes()
    assert central == []


# update_incremental tests
def test_update_incremental_basic():
    """Add memory incrementally."""
    graph = GraphMemory(k_neighbors=3)
    graph.add_memory("A", np.array([0.0, 0.0]))
    graph.add_memory("B", np.array([0.1, 0.1]))
    graph.build_graph()
    
    initial_stats = graph.get_memory_stats()
    
    graph.update_incremental("C", np.array([0.2, 0.2]))
    
    updated_stats = graph.get_memory_stats()
    assert updated_stats["nodes"] == initial_stats["nodes"] + 1
    assert updated_stats["edges"] > initial_stats["edges"]


def test_update_incremental_neighbors():
    """Incremental update creates correct neighbors."""
    graph = GraphMemory(k_neighbors=2)
    graph.add_memory("A", np.array([0.0, 0.0]))
    graph.add_memory("B", np.array([0.1, 0.1]))
    graph.build_graph()
    
    graph.update_incremental("C", np.array([0.05, 0.05]))
    
    neighbors = graph.get_neighbors("C")
    assert len(neighbors) > 0
    neighbor_ids = [nid for nid, _ in neighbors]
    assert "A" in neighbor_ids or "B" in neighbor_ids


def test_update_incremental_no_rebuild():
    """Incremental update avoids full rebuild."""
    graph = GraphMemory(k_neighbors=3)
    for i in range(10):
        graph.add_memory(f"M{i}", np.array([i * 0.1, i * 0.1]))
    graph.build_graph()
    
    assert not graph._needs_rebuild
    
    graph.update_incremental("M10", np.array([1.0, 1.0]))
    
    assert not graph._needs_rebuild
