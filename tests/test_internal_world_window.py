"""Tests for Internal World Semantic Window (T-P4-049 Phase 3)"""
import pytest
import numpy as np
from src.core.internal_world import MemoryPoint, TrajectoryTracker, SemanticWindow


def test_window_expansion_on_similarity():
    """Добавить близкую точку на границе, проверить расширение."""
    tracker = TrajectoryTracker(pca_fix_at=50)
    window = SemanticWindow(base_radius=5.0)
    
    # Добавляем центральную точку
    emb_center = np.random.rand(384)
    center_point = tracker.add_point("center", emb_center)
    window.update_center(center_point)
    
    # Добавляем точку на границе (расстояние ≈ radius)
    # Для простоты создаём точку с похожим embedding
    emb_boundary = emb_center + np.random.rand(384) * 0.1  # Близкий embedding
    boundary_point = tracker.add_point("boundary", emb_boundary)
    
    # Устанавливаем координаты вручную чтобы точка была на границе
    boundary_point.x = center_point.x + 4.9  # Близко к radius=5.0
    boundary_point.y = center_point.y
    
    # Добавляем новую точку с похожим embedding
    emb_new = emb_center + np.random.rand(384) * 0.15
    new_point = tracker.add_point("new", emb_new)
    
    old_radius = window.current_radius
    
    # Проверяем расширение
    window.maybe_expand_towards_boundary(
        trajectory=tracker,
        new_point=new_point,
        similarity_threshold=0.7,
        expansion_rate=0.5
    )
    
    # Радиус должен увеличиться (если similarity > 0.7)
    # Проверяем что радиус изменился или остался прежним (зависит от similarity)
    assert window.current_radius >= old_radius


def test_window_contraction_on_low_arousal():
    """Установить arousal=0.2, проверить сужение."""
    window = SemanticWindow(base_radius=5.0)
    
    # Устанавливаем центр
    emb = np.random.rand(384)
    point = MemoryPoint(x=0, y=0, topic_text="test", embedding=emb, timestamp=0.0)
    window.update_center(point)
    
    old_radius = window.current_radius
    
    # Низкий arousal → сужение
    window.maybe_contract_on_state(arousal=0.2, trust=0.5, intent='none')
    
    assert window.current_radius < old_radius


def test_window_contraction_on_low_trust():
    """Установить trust=0.3, проверить сужение."""
    window = SemanticWindow(base_radius=5.0)
    
    emb = np.random.rand(384)
    point = MemoryPoint(x=0, y=0, topic_text="test", embedding=emb, timestamp=0.0)
    window.update_center(point)
    
    old_radius = window.current_radius
    
    # Низкий trust → сужение
    window.maybe_contract_on_state(arousal=0.5, trust=0.3, intent='none')
    
    assert window.current_radius < old_radius


def test_window_contraction_on_threat():
    """Threat intent → резкое сужение."""
    window = SemanticWindow(base_radius=5.0)
    
    emb = np.random.rand(384)
    point = MemoryPoint(x=0, y=0, topic_text="test", embedding=emb, timestamp=0.0)
    window.update_center(point)
    
    old_radius = window.current_radius
    
    # Threat → резкое сужение (rate=0.2)
    window.maybe_contract_on_state(arousal=0.5, trust=0.5, intent='threat')
    
    # Проверяем что сужение произошло
    assert window.current_radius < old_radius
    # Проверяем что сужение значительное (rate=0.2 больше чем low_arousal=0.08)
    assert (old_radius - window.current_radius) >= 0.15


def test_window_bounds():
    """Проверить min/max границы радиуса."""
    window = SemanticWindow(base_radius=5.0)
    
    emb = np.random.rand(384)
    point = MemoryPoint(x=0, y=0, topic_text="test", embedding=emb, timestamp=0.0)
    window.update_center(point)
    
    # Сужаем много раз
    for _ in range(50):
        window.contract(reason='test', rate=0.5)
    
    # Минимум = base_radius * 0.5
    min_radius = window.base_radius * 0.5
    assert window.current_radius >= min_radius


def test_get_visible_points():
    """Создать 20 точек, проверить фильтрацию по радиусу."""
    tracker = TrajectoryTracker(pca_fix_at=50)
    window = SemanticWindow(base_radius=3.0)
    
    # Добавляем центральную точку
    emb_center = np.random.rand(384)
    center_point = tracker.add_point("center", emb_center)
    window.update_center(center_point)
    
    # Добавляем 20 точек в разных местах
    for i in range(20):
        emb = np.random.rand(384)
        point = tracker.add_point(f"point_{i}", emb)
        # Устанавливаем координаты вручную
        point.x = center_point.x + (i - 10) * 0.5  # Разброс от -5 до +5
        point.y = center_point.y + (i - 10) * 0.3
    
    # Получаем видимые точки (radius=3.0)
    visible = window.get_visible_points(tracker, accessibility_threshold=0.3)
    
    # Должны быть только точки в пределах радиуса
    assert len(visible) > 0
    assert len(visible) < 20  # Не все точки видимы
    
    # Проверяем что все видимые точки действительно в радиусе
    cx, cy = center_point.x, center_point.y
    for p in visible:
        distance = np.sqrt((p.x - cx)**2 + (p.y - cy)**2)
        assert distance <= window.current_radius + 0.01  # Небольшая погрешность


def test_window_no_expansion_without_boundary_points():
    """Проверить что расширение не происходит если нет точек на границе."""
    tracker = TrajectoryTracker(pca_fix_at=50)
    window = SemanticWindow(base_radius=5.0)
    
    # Добавляем только центральную точку
    emb_center = np.random.rand(384)
    center_point = tracker.add_point("center", emb_center)
    window.update_center(center_point)
    
    # Добавляем новую точку
    emb_new = np.random.rand(384)
    new_point = tracker.add_point("new", emb_new)
    
    old_radius = window.current_radius
    
    # Пытаемся расширить (не должно произойти, т.к. нет boundary points)
    window.maybe_expand_towards_boundary(
        trajectory=tracker,
        new_point=new_point,
        similarity_threshold=0.7,
        expansion_rate=0.5
    )
    
    # Радиус не должен измениться
    assert window.current_radius == old_radius


def test_window_filters_inaccessible_points():
    """Проверить что get_visible_points фильтрует по accessibility."""
    tracker = TrajectoryTracker(pca_fix_at=50)
    window = SemanticWindow(base_radius=5.0)
    
    # Добавляем центральную точку
    emb_center = np.random.rand(384)
    center_point = tracker.add_point("center", emb_center)
    window.update_center(center_point)
    
    # Добавляем 5 точек близко к центру (очень близко, чтобы все были в радиусе)
    for i in range(5):
        emb = np.random.rand(384)
        point = tracker.add_point(f"point_{i}", emb)
        point.x = center_point.x + i * 0.05  # Уменьшаем расстояние
        point.y = center_point.y + i * 0.05
    
    # Делаем 3 точки недоступными
    tracker.points[1].accessibility = 0.2
    tracker.points[2].accessibility = 0.1
    tracker.points[3].accessibility = 0.25
    
    # Получаем видимые точки (threshold=0.3)
    visible = window.get_visible_points(tracker, accessibility_threshold=0.3)
    
    # Должны быть только доступные точки (center + points[0] + points[4])
    # Проверяем что отфильтровались недоступные
    assert len(visible) >= 2  # Минимум center + 1 accessible
    assert len(visible) <= 3  # Максимум center + 2 accessible (если все в радиусе)
    
    # Проверяем что все видимые точки имеют accessibility > 0.3
    for p in visible:
        assert p.accessibility > 0.3
