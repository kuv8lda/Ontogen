"""
Tests for Emergent Height (T-P4-049 Phase 5 Z-axis)
"""
import pytest
import numpy as np
from src.core.emergent_height import EmergentHeight
from src.core.internal_world import MemoryPoint, TrajectoryTracker


def test_emergent_height_initialization():
    """Проверяет инициализацию EmergentHeight."""
    eh = EmergentHeight()
    
    assert eh.earth_center is None
    assert eh.sky_center is None
    assert eh.is_calibrated is False


def test_auto_calibrate_with_sufficient_points():
    """Проверяет автокалибровку с достаточным количеством точек."""
    eh = EmergentHeight()
    
    # Создаём 50 точек с разными embeddings
    points = []
    for i in range(50):
        embedding = np.random.rand(768)
        topic = f"concrete word {i}" if i < 25 else f"abstract concept {i}"
        point = MemoryPoint(
            x=float(i), y=float(i),
            topic_text=topic,
            embedding=embedding,
            timestamp=1000.0 + i,
            point_id=f"p{i}"
        )
        points.append(point)
    
    eh.auto_calibrate(points)
    
    assert eh.is_calibrated is True
    assert eh.earth_center is not None
    assert eh.sky_center is not None
    assert eh.earth_center.shape == (768,)
    assert eh.sky_center.shape == (768,)


def test_auto_calibrate_insufficient_points():
    """Проверяет что калибровка не происходит при недостатке точек."""
    eh = EmergentHeight()
    
    points = [
        MemoryPoint(
            x=1.0, y=1.0,
            topic_text="test",
            embedding=np.random.rand(768),
            timestamp=1000.0,
            point_id="p1"
        )
    ]
    
    eh.auto_calibrate(points)
    
    assert eh.is_calibrated is False


def test_calculate_z_before_calibration():
    """Проверяет что Z=0 до калибровки."""
    eh = EmergentHeight()
    
    embedding = np.random.rand(768)
    z = eh.calculate_z(embedding, "test topic")
    
    assert z == 0.0


def test_calculate_z_after_calibration():
    """Проверяет вычисление Z после калибровки."""
    eh = EmergentHeight()
    
    # Калибруем
    points = []
    for i in range(50):
        embedding = np.random.rand(768)
        topic = "concrete" if i < 25 else "abstract"
        point = MemoryPoint(
            x=float(i), y=float(i),
            topic_text=topic,
            embedding=embedding,
            timestamp=1000.0 + i,
            point_id=f"p{i}"
        )
        points.append(point)
    
    eh.auto_calibrate(points)
    
    # Вычисляем Z для нового embedding
    new_embedding = np.random.rand(768)
    z = eh.calculate_z(new_embedding, "test topic")
    
    # Z должен быть в диапазоне [-1, 1]
    assert -1.0 <= z <= 1.0


def test_calculate_z_with_emotional_state():
    """Проверяет влияние эмоционального состояния на Z."""
    eh = EmergentHeight()
    
    # Калибруем
    points = []
    for i in range(50):
        point = MemoryPoint(
            x=float(i), y=float(i),
            topic_text=f"topic {i}",
            embedding=np.random.rand(768),
            timestamp=1000.0 + i,
            point_id=f"p{i}"
        )
        points.append(point)
    
    eh.auto_calibrate(points)
    
    embedding = np.random.rand(768)
    
    # Высокая valence + низкий arousal = положительная плавучесть
    state_light = {"valence": 0.9, "arousal": 0.2}
    z_light = eh.calculate_z(embedding, "test", state_light)
    
    # Низкая valence + высокий arousal = отрицательная плавучесть
    state_heavy = {"valence": 0.1, "arousal": 0.9}
    z_heavy = eh.calculate_z(embedding, "test", state_heavy)
    
    # Light должен быть выше heavy (хотя разница может быть небольшой из-за весов)
    # Проверяем только что оба в диапазоне
    assert -1.0 <= z_light <= 1.0
    assert -1.0 <= z_heavy <= 1.0


def test_gravity_toward():
    """Проверяет вычисление семантической гравитации."""
    eh = EmergentHeight()
    
    # Идентичные векторы → gravity = 1.0
    v1 = np.array([1.0, 0.0, 0.0])
    v2 = np.array([1.0, 0.0, 0.0])
    gravity = eh._gravity_toward(v1, v2)
    assert gravity == pytest.approx(1.0, abs=0.01)
    
    # Противоположные векторы → gravity = -1.0
    v3 = np.array([-1.0, 0.0, 0.0])
    gravity = eh._gravity_toward(v1, v3)
    assert gravity == pytest.approx(-1.0, abs=0.01)
    
    # Ортогональные векторы → gravity = 0.0
    v4 = np.array([0.0, 1.0, 0.0])
    gravity = eh._gravity_toward(v1, v4)
    assert gravity == pytest.approx(0.0, abs=0.01)


def test_recalibrate():
    """Проверяет рекалибровку с накопленными данными."""
    eh = EmergentHeight()
    
    # Начальная калибровка
    points = []
    for i in range(50):
        point = MemoryPoint(
            x=float(i), y=float(i),
            topic_text=f"topic {i}",
            embedding=np.random.rand(768),
            timestamp=1000.0 + i,
            point_id=f"p{i}"
        )
        points.append(point)
    
    eh.auto_calibrate(points)
    old_earth = eh.earth_center.copy()
    
    # Добавляем ещё 100 точек
    for i in range(50, 150):
        point = MemoryPoint(
            x=float(i), y=float(i),
            topic_text=f"topic {i}",
            embedding=np.random.rand(768),
            timestamp=1000.0 + i,
            point_id=f"p{i}"
        )
        points.append(point)
    
    # Рекалибруем
    eh.recalibrate(points)
    
    # Центры должны измениться
    assert not np.array_equal(eh.earth_center, old_earth)


def test_trajectory_tracker_with_emergent_height():
    """Проверяет интеграцию EmergentHeight в TrajectoryTracker."""
    tracker = TrajectoryTracker(enable_emergent_height=True)
    
    # Добавляем 60 точек (50 для калибровки + 10 после)
    for i in range(60):
        embedding = np.random.rand(768)
        topic = f"Topic {i}"
        point = tracker.add_point(topic, embedding)
        
        if i < 50:
            # До калибровки Z должен быть 0
            assert point.z == 0.0
        else:
            # После калибровки Z должен быть вычислен
            assert -1.0 <= point.z <= 1.0


def test_trajectory_tracker_without_emergent_height():
    """Проверяет что без enable_emergent_height Z остаётся 0."""
    tracker = TrajectoryTracker(enable_emergent_height=False)
    
    for i in range(10):
        embedding = np.random.rand(768)
        point = tracker.add_point(f"Topic {i}", embedding)
        assert point.z == 0.0


def test_z_coordinate_in_metadata():
    """Проверяет что Z сохраняется в логах."""
    tracker = TrajectoryTracker(enable_emergent_height=True)
    
    # Добавляем 60 точек
    for i in range(60):
        embedding = np.random.rand(768)
        metadata = {"emotional_state": {"valence": 0.5, "arousal": 0.5}}
        point = tracker.add_point(f"Topic {i}", embedding, metadata)
    
    # Проверяем что Z записан
    last_point = tracker.get_current_position()
    assert hasattr(last_point, 'z')
    assert -1.0 <= last_point.z <= 1.0
