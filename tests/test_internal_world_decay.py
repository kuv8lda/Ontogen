"""Tests for Internal World Decay (T-P4-049 Phase 2)"""
import pytest
import numpy as np
import time
from src.core.internal_world import MemoryPoint, TrajectoryTracker


def test_decay_reduces_accessibility():
    """Не посещать точку 100 шагов, проверить accessibility < 0.5."""
    tracker = TrajectoryTracker(pca_fix_at=50)
    
    # Добавляем точку
    emb = np.random.rand(384)
    point = tracker.add_point("test point", emb)
    
    # Имитируем прошедшее время (301 секунда)
    point.timestamp = time.time() - 301.0
    
    # Применяем decay несколько раз (0.95^15 ≈ 0.46)
    for _ in range(15):
        tracker.apply_decay(decay_threshold=300.0, decay_rate=0.95)
    
    # Проверяем что accessibility упала
    assert point.accessibility < 0.5


def test_visit_resets_accessibility():
    """Посетить заброшенную точку, проверить accessibility=1.0."""
    tracker = TrajectoryTracker(pca_fix_at=50)
    
    # Добавляем точку
    emb = np.random.rand(384)
    point = tracker.add_point("test point", emb)
    
    # Имитируем прошедшее время и decay
    point.timestamp = time.time() - 301.0
    tracker.apply_decay(decay_threshold=300.0, decay_rate=0.95)
    
    # Проверяем что accessibility упала
    assert point.accessibility < 1.0
    
    # Посещаем точку
    tracker.record_visit(point.point_id)
    
    # Проверяем что accessibility восстановилась
    assert point.accessibility == 1.0


def test_get_accessible_points_filters():
    """Создать 10 точек, заброшить 5, проверить фильтрацию."""
    tracker = TrajectoryTracker(pca_fix_at=50)
    
    # Добавляем 10 точек
    for i in range(10):
        emb = np.random.rand(384)
        tracker.add_point(f"point {i}", emb)
    
    # Имитируем прошедшее время для первых 5 точек
    now = time.time()
    for i in range(5):
        tracker.points[i].timestamp = now - 301.0
    
    # Применяем decay много раз чтобы первые 5 точек упали ниже 0.3
    for _ in range(25):
        tracker.apply_decay(decay_threshold=300.0, decay_rate=0.95)
    
    # Получаем доступные точки (threshold=0.3)
    accessible = tracker.get_accessible_points(threshold=0.3)
    
    # Проверяем что отфильтровались заброшенные точки
    assert len(accessible) < 10
    # Последние 5 точек должны быть доступны (они не старше порога)
    assert len(accessible) == 5


def test_maybe_apply_decay_scheduling():
    """Проверить что decay применяется каждые N шагов."""
    tracker = TrajectoryTracker(pca_fix_at=50)
    
    # Добавляем точку
    emb = np.random.rand(384)
    point = tracker.add_point("test point", emb)
    point.timestamp = time.time() - 301.0
    
    initial_accessibility = point.accessibility
    
    # Вызываем maybe_apply_decay 9 раз (не должно применяться при decay_every=10)
    for _ in range(9):
        tracker.maybe_apply_decay(decay_every=10, decay_threshold=300.0, decay_rate=0.95)
    
    assert point.accessibility == initial_accessibility
    
    # 10-й вызов должен применить decay
    tracker.maybe_apply_decay(decay_every=10, decay_threshold=300.0, decay_rate=0.95)
    
    assert point.accessibility < initial_accessibility


def test_decay_respects_last_visit():
    """Проверить что decay учитывает last_visit, а не только timestamp."""
    tracker = TrajectoryTracker(pca_fix_at=50)
    
    # Добавляем точку давно
    emb = np.random.rand(384)
    point = tracker.add_point("test point", emb)
    point.timestamp = time.time() - 1000.0
    
    # Посещаем точку недавно
    tracker.record_visit(point.point_id)
    
    # Применяем decay (порог 300 секунд)
    tracker.apply_decay(decay_threshold=300.0, decay_rate=0.95)
    
    # Точка не должна деградировать, т.к. last_visit недавно
    assert point.accessibility == 1.0


def test_decay_disabled_when_decay_every_zero():
    """Проверить что decay не применяется при decay_every=0."""
    tracker = TrajectoryTracker(pca_fix_at=50)
    
    emb = np.random.rand(384)
    point = tracker.add_point("test point", emb)
    point.timestamp = time.time() - 301.0
    
    initial_accessibility = point.accessibility
    
    # Вызываем с decay_every=0
    for _ in range(20):
        tracker.maybe_apply_decay(decay_every=0, decay_threshold=300.0, decay_rate=0.95)
    
    # Accessibility не должна измениться
    assert point.accessibility == initial_accessibility


def test_accessibility_bounds():
    """Проверить что accessibility остаётся в пределах [0, 1]."""
    tracker = TrajectoryTracker(pca_fix_at=50)
    
    emb = np.random.rand(384)
    point = tracker.add_point("test point", emb)
    point.timestamp = time.time() - 301.0
    
    # Применяем decay много раз
    for _ in range(100):
        tracker.apply_decay(decay_threshold=300.0, decay_rate=0.95)
    
    # Проверяем границы
    assert 0.0 <= point.accessibility <= 1.0
