"""Tests for SemanticWindow (T-P4-049 Phase 3)."""
import numpy as np
import pytest
from src.core.internal_world import TrajectoryTracker, SemanticWindow, MemoryPoint


def test_window_get_visible_points():
    """Test filtering points by radius and accessibility."""
    tracker = TrajectoryTracker(pca_fix_at=50)
    
    # Add 10 points
    for i in range(10):
        emb = np.random.rand(768)
        tracker.add_point(f"topic_{i}", emb, {"index": i})
    
    # Create window centered on first point
    window = SemanticWindow(base_radius=3.0)
    window.update_center(tracker.points[0])
    
    # Get visible points
    visible = window.get_visible_points(tracker)
    
    # Should have at least center point
    assert len(visible) >= 1
    assert tracker.points[0] in visible


def test_window_expansion():
    """Test window expansion mechanism."""
    tracker = TrajectoryTracker(pca_fix_at=50)
    emb = np.random.rand(768)
    point = tracker.add_point("test", emb)
    
    window = SemanticWindow(base_radius=5.0)
    window.update_center(point)
    
    old_radius = window.current_radius
    window.expand_towards(point, reason="test_expansion", expansion_rate=0.5)
    
    assert window.current_radius > old_radius
    assert window.current_radius == old_radius + 0.5


def test_window_contraction():
    """Test window contraction with min bound."""
    tracker = TrajectoryTracker(pca_fix_at=50)
    emb = np.random.rand(768)
    point = tracker.add_point("test", emb)
    
    window = SemanticWindow(base_radius=5.0)
    window.update_center(point)
    
    old_radius = window.current_radius
    window.contract(reason="test_contraction", rate=0.5)
    
    assert window.current_radius < old_radius
    # Should not go below base_radius * 0.5
    assert window.current_radius >= window.base_radius * 0.5


def test_window_contraction_min_bound():
    """Test that contraction respects minimum radius."""
    window = SemanticWindow(base_radius=5.0)
    
    # Contract many times
    for _ in range(20):
        window.contract(reason="stress_test", rate=1.0)
    
    # Should stop at base_radius * 0.5
    assert window.current_radius >= window.base_radius * 0.5


def test_window_filters_low_accessibility():
    """Test that low accessibility points are filtered out."""
    tracker = TrajectoryTracker(pca_fix_at=50)
    
    # Add points
    for i in range(5):
        emb = np.random.rand(768)
        tracker.add_point(f"topic_{i}", emb)
    
    # Set some points to low accessibility
    tracker.points[1].accessibility = 0.1
    tracker.points[2].accessibility = 0.2
    
    window = SemanticWindow(base_radius=10.0)  # Large radius to include all
    window.update_center(tracker.points[0])
    
    visible = window.get_visible_points(tracker, accessibility_threshold=0.3)
    
    # Points with accessibility < 0.3 should be filtered
    assert tracker.points[1] not in visible
    assert tracker.points[2] not in visible


def test_window_update_center():
    """Test moving window center."""
    tracker = TrajectoryTracker(pca_fix_at=50)
    
    emb1 = np.random.rand(768)
    emb2 = np.random.rand(768)
    point1 = tracker.add_point("topic1", emb1)
    point2 = tracker.add_point("topic2", emb2)
    
    window = SemanticWindow(base_radius=5.0)
    window.update_center(point1)
    assert window.center_point == point1
    
    window.update_center(point2)
    assert window.center_point == point2


def test_window_no_center_returns_empty():
    """Test that get_visible_points returns empty when no center set."""
    tracker = TrajectoryTracker(pca_fix_at=50)
    emb = np.random.rand(768)
    tracker.add_point("test", emb)
    
    window = SemanticWindow(base_radius=5.0)
    # Don't set center
    
    visible = window.get_visible_points(tracker)
    assert len(visible) == 0
