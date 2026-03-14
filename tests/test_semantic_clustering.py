"""Tests for Semantic Clustering (Iteration G)"""
import pytest
import numpy as np
from src.core.semantic_clustering import SemanticClusterer, MemoryClusterManager


def test_clusterer_fit():
    """Test basic clustering."""
    clusterer = SemanticClusterer()
    
    # Create 3 distinct clusters
    cluster1 = np.random.randn(10, 5) + [0, 0, 0, 0, 0]
    cluster2 = np.random.randn(10, 5) + [5, 5, 5, 5, 5]
    cluster3 = np.random.randn(10, 5) + [-5, -5, -5, -5, -5]
    
    embeddings = np.vstack([cluster1, cluster2, cluster3])
    
    labels = clusterer.fit(embeddings, n_clusters=3)
    
    assert len(labels) == 30
    assert len(np.unique(labels)) == 3


def test_clusterer_auto_determine():
    """Test auto-determination of clusters."""
    clusterer = SemanticClusterer()
    
    embeddings = np.random.randn(20, 5)
    labels = clusterer.fit(embeddings)
    
    assert len(labels) == 20
    assert len(np.unique(labels)) >= 2


def test_get_cluster_centers():
    """Test cluster center calculation."""
    clusterer = SemanticClusterer()
    
    embeddings = np.array([[0, 0], [1, 1], [10, 10], [11, 11]])
    labels = clusterer.fit(embeddings, n_clusters=2)
    
    centers = clusterer.get_cluster_centers(embeddings)
    
    assert len(centers) == 2
    for center in centers.values():
        assert center.shape == (2,)


def test_get_cluster_sizes():
    """Test cluster size calculation."""
    clusterer = SemanticClusterer()
    
    embeddings = np.random.randn(20, 5)
    clusterer.fit(embeddings, n_clusters=3)
    
    sizes = clusterer.get_cluster_sizes()
    
    assert len(sizes) == 3
    assert sum(sizes.values()) == 20


def test_memory_cluster_manager():
    """Test memory clustering manager."""
    manager = MemoryClusterManager(min_cluster_size=2)
    
    points_data = [
        {'point_id': 'p1', 'embedding': np.array([0, 0, 0])},
        {'point_id': 'p2', 'embedding': np.array([0.1, 0.1, 0.1])},
        {'point_id': 'p3', 'embedding': np.array([5, 5, 5])},
        {'point_id': 'p4', 'embedding': np.array([5.1, 5.1, 5.1])}
    ]
    
    clusters = manager.cluster_memories(points_data, n_clusters=2)
    
    assert len(clusters) == 2
    assert all(len(points) > 0 for points in clusters.values())


def test_get_cluster_for_point():
    """Test getting cluster for specific point."""
    manager = MemoryClusterManager()
    
    points_data = [
        {'point_id': 'p1', 'embedding': np.array([0, 0])},
        {'point_id': 'p2', 'embedding': np.array([5, 5])},
        {'point_id': 'p3', 'embedding': np.array([0.1, 0.1])}
    ]
    
    manager.cluster_memories(points_data, n_clusters=2)
    
    cluster_id = manager.get_cluster_for_point('p1')
    assert cluster_id is not None


def test_get_points_in_cluster():
    """Test getting all points in cluster."""
    manager = MemoryClusterManager()
    
    points_data = [
        {'point_id': f'p{i}', 'embedding': np.random.randn(3)}
        for i in range(10)
    ]
    
    clusters = manager.cluster_memories(points_data, n_clusters=2)
    
    for cluster_id in clusters:
        points = manager.get_points_in_cluster(cluster_id)
        assert len(points) > 0


def test_get_cluster_summary():
    """Test cluster summary statistics."""
    manager = MemoryClusterManager()
    
    points_data = [
        {'point_id': f'p{i}', 'embedding': np.random.randn(5)}
        for i in range(20)
    ]
    
    manager.cluster_memories(points_data, n_clusters=3)
    summary = manager.get_cluster_summary()
    
    assert 'n_clusters' in summary
    assert 'n_points' in summary
    assert summary['n_points'] == 20


def test_insufficient_points():
    """Test handling of insufficient points."""
    manager = MemoryClusterManager(min_cluster_size=5)
    
    points_data = [
        {'point_id': 'p1', 'embedding': np.array([0, 0])},
        {'point_id': 'p2', 'embedding': np.array([1, 1])}
    ]
    
    clusters = manager.cluster_memories(points_data)
    
    assert len(clusters) == 1
    assert len(clusters[0]) == 2
