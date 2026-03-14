"""Tests for Smooth Window Manager (T-P4-049 Phase 5.3)"""
import pytest
import numpy as np
from dataclasses import dataclass
from src.core.smooth_window import SmoothWindowManager


@dataclass
class MockPoint:
    """Mock MemoryPoint for testing."""
    x: float
    y: float
    point_id: str


def test_get_context_core_zone():
    """Проверяет получение точек в core zone."""
    manager = SmoothWindowManager(base_radius=5.0)
    
    center = MockPoint(0.0, 0.0, "center")
    points = [
        MockPoint(1.0, 1.0, "p1"),  # distance ~1.4, in core
        MockPoint(3.0, 3.0, "p2"),  # distance ~4.2, in core
        MockPoint(10.0, 10.0, "p3")  # distance ~14.1, outside
    ]
    
    visible = manager.get_context(center, points)
    
    assert len(visible) == 2
    assert any(p.point_id == "p1" for p in visible)
    assert any(p.point_id == "p2" for p in visible)


def test_get_context_fade_zone():
    """Проверяет получение точек в fade zone."""
    manager = SmoothWindowManager(base_radius=5.0, fade_multiplier=1.5)
    
    center = MockPoint(0.0, 0.0, "center")
    points = [
        MockPoint(6.0, 0.0, "p1"),  # distance 6.0, in fade (5 < 6 < 7.5)
        MockPoint(0.0, 7.0, "p2"),  # distance 7.0, in fade
        MockPoint(10.0, 0.0, "p3")  # distance 10.0, outside
    ]
    
    visible = manager.get_context(center, points)
    
    assert len(visible) == 2
    assert any(p.point_id == "p1" for p in visible)
    assert any(p.point_id == "p2" for p in visible)


def test_apply_fade_weights_core():
    """Проверяет веса в core zone."""
    manager = SmoothWindowManager(base_radius=5.0)
    
    center = MockPoint(0.0, 0.0, "center")
    points = [MockPoint(2.0, 2.0, "p1")]  # distance ~2.8, in core
    
    weighted = manager.apply_fade_weights(center, points)
    
    assert len(weighted) == 1
    assert weighted[0][1] == 1.0  # Full weight


def test_apply_fade_weights_fade():
    """Проверяет веса в fade zone."""
    manager = SmoothWindowManager(base_radius=5.0, fade_multiplier=1.5)
    
    center = MockPoint(0.0, 0.0, "center")
    points = [MockPoint(6.0, 0.0, "p1")]  # distance 6.0, in fade
    
    weighted = manager.apply_fade_weights(center, points)
    
    assert len(weighted) == 1
    assert weighted[0][1] == 0.5  # Reduced weight


def test_apply_fade_weights_outside():
    """Проверяет что точки вне зоны имеют вес 0."""
    manager = SmoothWindowManager(base_radius=5.0, fade_multiplier=1.5)
    
    center = MockPoint(0.0, 0.0, "center")
    points = [MockPoint(10.0, 0.0, "p1")]  # distance 10.0, outside
    
    weighted = manager.apply_fade_weights(center, points)
    
    assert len(weighted) == 0  # Filtered out


def test_context_buffer():
    """Проверяет работу context buffer."""
    manager = SmoothWindowManager(context_buffer_size=3)
    
    p1 = MockPoint(1.0, 1.0, "p1")
    p2 = MockPoint(2.0, 2.0, "p2")
    p3 = MockPoint(3.0, 3.0, "p3")
    
    manager.update_context_buffer(p1)
    manager.update_context_buffer(p2)
    manager.update_context_buffer(p3)
    
    assert len(manager.context_buffer) == 3
    assert p1 in manager.context_buffer
    assert p2 in manager.context_buffer
    assert p3 in manager.context_buffer


def test_context_buffer_rotation():
    """Проверяет ротацию context buffer при переполнении."""
    manager = SmoothWindowManager(context_buffer_size=2)
    
    p1 = MockPoint(1.0, 1.0, "p1")
    p2 = MockPoint(2.0, 2.0, "p2")
    p3 = MockPoint(3.0, 3.0, "p3")
    
    manager.update_context_buffer(p1)
    manager.update_context_buffer(p2)
    manager.update_context_buffer(p3)
    
    assert len(manager.context_buffer) == 2
    assert p1 not in manager.context_buffer  # Rotated out
    assert p2 in manager.context_buffer
    assert p3 in manager.context_buffer


def test_context_buffer_in_get_context():
    """Проверяет что context buffer добавляется в get_context."""
    manager = SmoothWindowManager(base_radius=5.0, context_buffer_size=5)
    
    center = MockPoint(0.0, 0.0, "center")
    far_point = MockPoint(20.0, 20.0, "far")  # Outside all zones
    
    # Add to buffer
    manager.update_context_buffer(far_point)
    
    # Should be included despite being outside
    visible = manager.get_context(center, [far_point])
    assert len(visible) == 1
    assert visible[0].point_id == "far"


def test_get_zone_core():
    """Проверяет определение core zone."""
    manager = SmoothWindowManager(base_radius=5.0)
    
    center = MockPoint(0.0, 0.0, "center")
    point = MockPoint(2.0, 2.0, "p1")  # distance ~2.8
    
    zone = manager.get_zone(center, point)
    assert zone == 'core'


def test_get_zone_fade():
    """Проверяет определение fade zone."""
    manager = SmoothWindowManager(base_radius=5.0, fade_multiplier=1.5)
    
    center = MockPoint(0.0, 0.0, "center")
    point = MockPoint(6.0, 0.0, "p1")  # distance 6.0
    
    zone = manager.get_zone(center, point)
    assert zone == 'fade'


def test_get_zone_outside():
    """Проверяет определение outside zone."""
    manager = SmoothWindowManager(base_radius=5.0, fade_multiplier=1.5)
    
    center = MockPoint(0.0, 0.0, "center")
    point = MockPoint(10.0, 0.0, "p1")  # distance 10.0
    
    zone = manager.get_zone(center, point)
    assert zone == 'outside'


def test_context_buffer_weight():
    """Проверяет что точки из context buffer имеют вес 0.3."""
    manager = SmoothWindowManager(base_radius=5.0, fade_multiplier=1.5)
    
    center = MockPoint(0.0, 0.0, "center")
    far_point = MockPoint(20.0, 20.0, "far")
    
    # Add to buffer
    manager.update_context_buffer(far_point)
    
    weighted = manager.apply_fade_weights(center, [far_point])
    
    assert len(weighted) == 1
    assert weighted[0][1] == 0.3  # Context buffer weight
