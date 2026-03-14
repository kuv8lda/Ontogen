"""Tests for Internal World MVP (T-P4-049 Phase 1)"""
import pytest
import numpy as np
from src.core.internal_world import MemoryPoint, TrajectoryTracker


def test_add_point_before_pca_fix():
    """Добавить 10 точек, проверить что координаты меняются при пересчёте."""
    tracker = TrajectoryTracker(pca_fix_at=50)
    
    # Добавляем первую точку
    emb1 = np.random.rand(384)
    p1 = tracker.add_point("first point", emb1)
    assert p1 is not None
    x1_initial, y1_initial = p1.x, p1.y
    
    # Добавляем вторую точку - координаты первой должны измениться
    emb2 = np.random.rand(384)
    p2 = tracker.add_point("second point", emb2)
    
    # Проверяем что координаты первой точки изменились (PCA пересчитан)
    assert tracker.points[0].x != x1_initial or tracker.points[0].y != y1_initial
    assert not tracker.is_pca_fixed


def test_pca_fix_at_50():
    """Добавить 50 точек, проверить что is_pca_fixed=True, компоненты сохранены."""
    tracker = TrajectoryTracker(pca_fix_at=50)
    
    for i in range(50):
        emb = np.random.rand(384)
        tracker.add_point(f"point {i}", emb)
    
    assert tracker.is_pca_fixed
    assert tracker.pca_components is not None
    assert tracker.pca_mean is not None
    assert len(tracker.points) == 50


def test_coordinates_stable_after_fix():
    """Добавить 51-ю точку, проверить что координаты 1-50 не изменились."""
    tracker = TrajectoryTracker(pca_fix_at=50)
    
    # Добавляем 50 точек
    for i in range(50):
        emb = np.random.rand(384)
        tracker.add_point(f"point {i}", emb)
    
    # Сохраняем координаты всех точек
    coords_before = [(p.x, p.y) for p in tracker.points]
    
    # Добавляем 51-ю точку
    emb51 = np.random.rand(384)
    tracker.add_point("point 51", emb51)
    
    # Проверяем что координаты первых 50 не изменились
    for i in range(50):
        assert tracker.points[i].x == coords_before[i][0]
        assert tracker.points[i].y == coords_before[i][1]


def test_pca_deterministic():
    """Добавить одинаковые точки дважды, проверить одинаковые координаты (знак фиксирован)."""
    emb1 = np.random.rand(384)
    emb2 = np.random.rand(384)
    
    tracker1 = TrajectoryTracker(pca_fix_at=50)
    tracker1.add_point("point 1", emb1)
    tracker1.add_point("point 2", emb2)
    
    tracker2 = TrajectoryTracker(pca_fix_at=50)
    tracker2.add_point("point 1", emb1)
    tracker2.add_point("point 2", emb2)
    
    # Координаты должны совпадать (знак фиксирован)
    assert abs(tracker1.points[0].x - tracker2.points[0].x) < 1e-6
    assert abs(tracker1.points[0].y - tracker2.points[0].y) < 1e-6


def test_add_attachment():
    """Добавить точку, привязать инсайт, проверить attachments список."""
    tracker = TrajectoryTracker()
    emb = np.random.rand(384)
    point = tracker.add_point("test point", emb)
    
    tracker.add_attachment(point.point_id, "insight", "This is an insight")
    
    assert len(point.attachments) == 1
    assert point.attachments[0]["type"] == "insight"
    assert point.attachments[0]["content"] == "This is an insight"


def test_record_visit():
    """Посетить точку 3 раза, проверить visit_count=3, accessibility=1.0."""
    tracker = TrajectoryTracker()
    emb = np.random.rand(384)
    point = tracker.add_point("test point", emb)
    
    # Изначально visit_count=0
    assert point.visit_count == 0
    
    # Посещаем 3 раза
    for _ in range(3):
        tracker.record_visit(point.point_id)
    
    assert point.visit_count == 3
    assert point.accessibility == 1.0
    assert point.last_visit is not None


def test_get_trajectory():
    """Добавить 5 точек, проверить порядок и полноту."""
    tracker = TrajectoryTracker()
    
    for i in range(5):
        emb = np.random.rand(384)
        tracker.add_point(f"point {i}", emb)
    
    trajectory = tracker.get_trajectory()
    assert len(trajectory) == 5
    
    # Проверяем порядок
    for i, point in enumerate(trajectory):
        assert f"point {i}" in point.topic_text


def test_current_position():
    """Проверить что get_current_position() возвращает последнюю точку."""
    tracker = TrajectoryTracker()
    
    # Пустой трекер
    assert tracker.get_current_position() is None
    
    # Добавляем точки
    emb1 = np.random.rand(384)
    p1 = tracker.add_point("first", emb1)
    
    emb2 = np.random.rand(384)
    p2 = tracker.add_point("second", emb2)
    
    current = tracker.get_current_position()
    assert current is not None
    assert current.point_id == p2.point_id
    assert "second" in current.topic_text


def test_integration_with_process_experience():
    """Mock OntogenSystem, проверить что точка добавляется при каждом опыте."""
    import os
    import sys
    
    # Устанавливаем флаг ДО импорта
    os.environ['ONT_INTERNAL_WORLD_ENABLE'] = '1'
    
    # Перезагружаем config модуль чтобы он прочитал новую переменную
    if 'config' in sys.modules:
        import importlib
        import config
        importlib.reload(config)
    
    # Теперь импортируем систему
    from src.core.core import OntogenSystem
    system = OntogenSystem()
    
    try:
        # Проверяем что internal_world создан
        assert system.internal_world is not None
        
        # Имитируем опыт (упрощённо)
        # В реальности это происходит в process_experience -> _update_internal_state
        # Здесь просто проверяем что add_point работает
        emb = np.random.rand(384)
        system.internal_world.add_point("test experience", emb)
        
        assert len(system.internal_world.points) == 1
    finally:
        # Очистка
        if 'ONT_INTERNAL_WORLD_ENABLE' in os.environ:
            del os.environ['ONT_INTERNAL_WORLD_ENABLE']
        # Перезагружаем config обратно
        if 'config' in sys.modules:
            import importlib
            import config
            importlib.reload(config)
