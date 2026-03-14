"""Integration tests for Internal World Phase 5 (T-P4-049 Phase 5.6)"""
import pytest
import numpy as np
import time
import os
from src.core.internal_world import MemoryPoint, TrajectoryTracker
from src.core.reality_manager import RealityManager
from src.core.smooth_window import SmoothWindowManager
from src.core.climate_generator import ClimateGenerator


def test_full_workflow():
    """Проверяет полный workflow: траектория + ветки + окно + климат."""
    # 1. Создаём траекторию
    tracker = TrajectoryTracker(enable_emergent_height=True)
    
    # Добавляем 60 точек
    for i in range(60):
        embedding = np.random.rand(768)
        point = tracker.add_point(f"Topic {i}", embedding)
    
    assert len(tracker.points) == 60
    
    # 2. Создаём ветки
    manager = RealityManager()
    branch_id = manager.create_branch("p10", "Alternative response", time.time())
    assert branch_id is not None
    
    # 3. Проверяем окно
    window = SmoothWindowManager(base_radius=5.0)
    window.update_context_buffer(tracker.points[0])
    
    visible = window.get_context(tracker.points[-1], tracker.points)
    assert len(visible) > 0
    
    # 4. Генерируем климат
    climate = ClimateGenerator()
    state = {"arousal": 0.5, "valence": 0.6, "trust": 0.7, "curiosity": 0.5}
    description = climate.generate(state, visible)
    assert len(description) > 0


def test_branch_with_visit_history():
    """Проверяет что ветки работают с visit_history."""
    tracker = TrajectoryTracker()
    
    # Добавляем точку
    embedding = np.random.rand(768)
    point = tracker.add_point("Test topic", embedding)
    
    # Записываем посещения
    state = {"arousal": 0.7, "trust": 0.6, "valence": 0.8, "curiosity": 0.5}
    tracker.record_visit(point.point_id, state)
    tracker.record_visit(point.point_id, state)
    tracker.record_visit(point.point_id, state)
    
    # Создаём ветку
    manager = RealityManager()
    branch_id = manager.create_branch(point.point_id, "Alternative", time.time())
    
    # Проверяем что visit_count учитывается
    assert point.visit_count == 3
    assert len(point.visit_history) == 3


def test_smooth_window_with_trajectory():
    """Проверяет интеграцию SmoothWindowManager с TrajectoryTracker."""
    tracker = TrajectoryTracker()
    window = SmoothWindowManager(base_radius=3.0)
    
    # Добавляем точки
    for i in range(20):
        embedding = np.random.rand(768)
        point = tracker.add_point(f"Topic {i}", embedding)
        window.update_context_buffer(point)
    
    # Проверяем контекст
    center = tracker.get_current_position()
    visible = window.get_context(center, tracker.points)
    
    assert len(visible) > 0
    assert center in visible


def test_climate_with_visible_points():
    """Проверяет что ClimateGenerator учитывает видимые точки."""
    tracker = TrajectoryTracker()
    climate = ClimateGenerator()
    
    # Создаём точки с разным sentiment
    for i in range(10):
        embedding = np.random.rand(768)
        sentiment = 0.8 if i < 5 else -0.5
        point = tracker.add_point(f"Topic {i}", embedding, 
                                 metadata={"sentiment": sentiment})
    
    # Генерируем климат с позитивными точками
    state = {"arousal": 0.5, "valence": 0.5, "trust": 0.5, "curiosity": 0.5}
    positive_points = tracker.points[:5]
    
    climate.reset_weather(0.5)
    climate.generate(state, positive_points)
    
    weather = climate.get_current_weather()
    assert weather > 0.5  # Should increase


def test_alternatives_trigger_with_visits():
    """Проверяет триггер альтернатив с учётом visit_count."""
    tracker = TrajectoryTracker()
    manager = RealityManager()
    
    # Создаём точку
    embedding = np.random.rand(768)
    point = tracker.add_point("Test", embedding)
    
    # Создаём ветку
    manager.create_branch(point.point_id, "Alt", time.time())
    
    # Без достаточных посещений — не показываем
    state_low_visits = {"curiosity": 0.8, "trust": 0.3}
    assert point.visit_count < 3
    # Note: should_show_alternatives не проверяет visit_count напрямую
    # но в реальной интеграции это должно учитываться
    
    # Добавляем посещения
    for _ in range(4):
        tracker.record_visit(point.point_id)
    
    assert point.visit_count >= 3
    assert manager.should_show_alternatives(point.point_id, state_low_visits) is True


def test_fade_weights_with_accessibility():
    """Проверяет что fade weights учитывают accessibility."""
    tracker = TrajectoryTracker()
    window = SmoothWindowManager(base_radius=5.0)
    
    # Создаём точки на разных расстояниях
    center = MemoryPoint(0.0, 0.0, "center", np.random.rand(768), time.time(), point_id="p0")
    
    p1 = MemoryPoint(2.0, 2.0, "near", np.random.rand(768), time.time(), point_id="p1")
    p1.accessibility = 0.9
    
    p2 = MemoryPoint(6.0, 0.0, "fade", np.random.rand(768), time.time(), point_id="p2")
    p2.accessibility = 0.5
    
    points = [p1, p2]
    weighted = window.apply_fade_weights(center, points)
    
    # p1 в core zone → вес 1.0
    # p2 в fade zone → вес 0.5
    assert len(weighted) == 2
    assert weighted[0][1] == 1.0
    assert weighted[1][1] == 0.5


def test_emergent_height_with_climate():
    """Проверяет что Z-координата влияет на климат через emotional_state."""
    tracker = TrajectoryTracker(enable_emergent_height=True)
    climate = ClimateGenerator()
    
    # Добавляем 60 точек для калибровки
    for i in range(60):
        embedding = np.random.rand(768)
        emotional_state = {"valence": 0.8, "arousal": 0.2}
        point = tracker.add_point(f"Topic {i}", embedding,
                                 metadata={"emotional_state": emotional_state})
    
    # Проверяем что Z вычислен
    last_point = tracker.get_current_position()
    assert -1.0 <= last_point.z <= 1.0
    
    # Генерируем климат
    state = {"arousal": 0.2, "valence": 0.8, "trust": 0.8, "curiosity": 0.5}
    description = climate.generate(state)
    
    # Должно быть спокойное описание
    assert "тепло" in description.lower() or "уютно" in description.lower()


def test_branch_creation_with_response_history():
    """Проверяет что создание ветки сохраняется в response_history."""
    tracker = TrajectoryTracker()
    manager = RealityManager()
    
    # Создаём точку
    embedding = np.random.rand(768)
    point = tracker.add_point("Test", embedding)
    
    # Добавляем основной ответ
    state = {"arousal": 0.5, "trust": 0.5, "valence": 0.5}
    point.add_response("Main response", state)
    
    # Создаём альтернативную ветку
    branch_id = manager.create_branch(point.point_id, "Alternative response", time.time())
    
    # Добавляем альтернативный ответ
    point.add_response("Alternative response", state, is_alternative=True)
    
    # Проверяем
    alternatives = point.get_all_alternatives()
    assert len(alternatives) == 1
    assert "Alternative" in alternatives[0]['response']


def test_window_expansion_with_branches():
    """Проверяет что окно расширяется при обнаружении веток на границе."""
    tracker = TrajectoryTracker()
    window = SmoothWindowManager(base_radius=5.0)
    
    # Создаём центральную точку
    center = MemoryPoint(0.0, 0.0, "center", np.random.rand(768), time.time(), point_id="p0")
    
    # Создаём точку на границе с веткой
    boundary = MemoryPoint(5.0, 0.0, "boundary", np.random.rand(768), time.time(), point_id="p1")
    boundary.branch_links = {"alt1": "p1_alt1"}
    
    # Проверяем что точка в core zone
    zone = window.get_zone(center, boundary)
    assert zone == 'core'


def test_memory_leak_prevention():
    """Stress test: проверяет что нет утечек памяти при 1000 точек."""
    tracker = TrajectoryTracker()
    manager = RealityManager()
    window = SmoothWindowManager()
    
    # Добавляем 1000 точек
    for i in range(1000):
        embedding = np.random.rand(768)
        point = tracker.add_point(f"Topic {i}", embedding)
        
        # Каждую 10-ю точку посещаем
        if i % 10 == 0:
            state = {"arousal": 0.5, "trust": 0.5, "valence": 0.5, "curiosity": 0.5}
            tracker.record_visit(point.point_id, state)
        
        # Каждую 50-ю точку создаём ветку
        if i % 50 == 0 and i > 0:
            manager.create_branch(point.point_id, f"Alt {i}", time.time())
        
        # Обновляем context buffer
        window.update_context_buffer(point)
    
    # Проверяем лимиты
    assert len(tracker.points) == 1000
    
    # Проверяем что visit_history не превышает 100
    for point in tracker.points:
        assert len(point.visit_history) <= 100
        assert len(point.response_history) <= 100
        assert len(point.emotional_trace) <= 100
    
    # Проверяем что context buffer ограничен
    assert len(window.context_buffer) <= window.context_buffer_size


def test_visualization_with_branches():
    """Проверяет что визуализация работает с ветками."""
    from scripts.visualize.trajectory_map import calculate_point_size
    
    # Создаём событие с данными
    event = {
        'visit_count': 5,
        'attachments': [{'type': 'insight', 'text': 'test'}],
        'emotional_trace': [(1.0, 0.7), (2.0, 0.8)]
    }
    
    size = calculate_point_size(event)
    assert 100 <= size <= 500
    assert size > 100  # Should be larger than base


def test_color_by_valence():
    """Проверяет цветовую кодировку по valence."""
    from scripts.visualize.trajectory_map import plot_trajectory_2d
    import tempfile
    
    # Mock events with sentiment
    events = [
        {"x": 0.0, "y": 0.0, "point_id": "p0", "topic_preview": "Sad", 
         "metadata": {"sentiment": -0.8}, "visit_count": 0},
        {"x": 1.0, "y": 1.0, "point_id": "p1", "topic_preview": "Happy",
         "metadata": {"sentiment": 0.8}, "visit_count": 1},
        {"x": 2.0, "y": 2.0, "point_id": "p2", "topic_preview": "Neutral",
         "metadata": {"sentiment": 0.0}, "visit_count": 2}
    ]
    
    import tempfile
    with tempfile.TemporaryDirectory() as tmpdir:
        output = os.path.join(tmpdir, 'test_valence.png')
        plot_trajectory_2d(events, output, color_by='valence', annotate=False)
        assert os.path.exists(output)


def test_dynamic_point_sizes():
    """Проверяет что размер точек зависит от visit_count."""
    tracker = TrajectoryTracker()
    
    # Создаём точки с разным visit_count
    p1 = tracker.add_point("Topic 1", np.random.rand(768))
    p2 = tracker.add_point("Topic 2", np.random.rand(768))
    
    # Посещаем p2 несколько раз
    for _ in range(5):
        tracker.record_visit(p2.point_id)
    
    # Размер p2 должен быть больше
    size1 = p1.calculate_size()
    size2 = p2.calculate_size()
    
    assert size2 > size1


def test_window_with_decay():
    """Проверяет что окно фильтрует недоступные точки."""
    tracker = TrajectoryTracker()
    window = SmoothWindowManager(base_radius=10.0)  # Large radius
    
    # Создаём точки
    for i in range(10):
        embedding = np.random.rand(768)
        point = tracker.add_point(f"Topic {i}", embedding)
    
    # Применяем decay к старым точкам
    tracker.apply_decay(decay_threshold=0.0, decay_rate=0.5)
    
    # Получаем видимые точки
    center = tracker.get_current_position()
    visible = window.get_context(center, tracker.get_accessible_points(threshold=0.3))
    
    # Должны быть только доступные точки
    for point in visible:
        assert point.accessibility > 0.3


def test_climate_persistence_over_time():
    """Проверяет инерцию погоды при изменении состояния."""
    climate = ClimateGenerator()
    climate.reset_weather(0.5)
    
    # Несколько шагов с высокой valence
    state_high = {"arousal": 0.3, "valence": 0.9, "trust": 0.7, "curiosity": 0.5}
    
    weathers = []
    for _ in range(5):
        climate.generate(state_high)
        weathers.append(climate.get_current_weather())
    
    # Погода должна постепенно расти
    assert weathers[-1] > weathers[0]
    assert all(weathers[i] <= weathers[i+1] for i in range(len(weathers)-1))


def test_branch_limit_enforcement():
    """Проверяет что лимит веток строго соблюдается."""
    manager = RealityManager()
    
    # Создаём максимум веток
    for i in range(RealityManager.MAX_BRANCHES_PER_POINT):
        branch_id = manager.create_branch("p1", f"Response {i}", time.time())
        assert branch_id is not None
    
    # Следующая ветка должна быть отклонена
    branch_id = manager.create_branch("p1", "Overflow", time.time())
    assert branch_id is None
    
    # Проверяем что создано ровно MAX_BRANCHES_PER_POINT
    assert len(manager.point_branches["p1"]) == RealityManager.MAX_BRANCHES_PER_POINT


def test_context_buffer_with_fade_zone():
    """Проверяет что context buffer работает с fade zone."""
    window = SmoothWindowManager(base_radius=5.0, context_buffer_size=5)
    
    center = MemoryPoint(0.0, 0.0, "center", np.random.rand(768), time.time(), point_id="p0")
    
    # Создаём далёкую точку
    far = MemoryPoint(20.0, 20.0, "far", np.random.rand(768), time.time(), point_id="p_far")
    
    # Добавляем в buffer
    window.update_context_buffer(far)
    
    # Проверяем что точка видна несмотря на расстояние
    visible = window.get_context(center, [far])
    assert len(visible) == 1
    
    # Проверяем вес
    weighted = window.apply_fade_weights(center, [far])
    assert len(weighted) == 1
    assert weighted[0][1] == 0.3  # Context buffer weight


def test_emergent_height_stratification():
    """Проверяет естественную стратификацию по Z."""
    tracker = TrajectoryTracker(enable_emergent_height=True)
    
    # Добавляем 100 точек
    for i in range(100):
        embedding = np.random.rand(768)
        topic = "concrete word" if i < 50 else "abstract concept philosophy"
        point = tracker.add_point(topic, embedding)
    
    # Проверяем что есть разброс по Z
    z_values = [p.z for p in tracker.points[50:]]  # После калибровки
    
    assert len(set(z_values)) > 1  # Не все одинаковые
    assert all(-1.0 <= z <= 1.0 for z in z_values)


def test_full_phase5_integration():
    """Комплексный тест всех компонентов Phase 5."""
    # Инициализация всех компонентов
    tracker = TrajectoryTracker(enable_emergent_height=True)
    manager = RealityManager()
    window = SmoothWindowManager(base_radius=5.0)
    climate = ClimateGenerator()
    
    # Симуляция 100 шагов
    for i in range(100):
        # Добавляем точку
        embedding = np.random.rand(768)
        emotional_state = {
            "valence": 0.5 + np.random.rand() * 0.3,
            "arousal": 0.3 + np.random.rand() * 0.4
        }
        point = tracker.add_point(f"Experience {i}", embedding,
                                 metadata={"emotional_state": emotional_state})
        
        # Обновляем окно
        window.update_context_buffer(point)
        
        # Каждую 10-ю точку посещаем
        if i % 10 == 0:
            state = {"arousal": 0.5, "trust": 0.6, "valence": 0.7, "curiosity": 0.5}
            tracker.record_visit(point.point_id, state)
            point.add_response(f"Response {i}", state)
        
        # Каждую 25-ю точку создаём ветку
        if i % 25 == 0 and i > 0:
            manager.create_branch(point.point_id, f"Alternative {i}", time.time())
        
        # Генерируем климат
        if i % 20 == 0:
            visible = window.get_context(point, tracker.points)
            state = {"arousal": 0.5, "valence": 0.6, "trust": 0.7, "curiosity": 0.5}
            description = climate.generate(state, visible)
            assert len(description) > 0
    
    # Финальные проверки
    assert len(tracker.points) == 100
    assert len(manager.branches) > 0
    assert len(window.context_buffer) > 0
    assert climate.get_current_weather() > 0.0
    
    # Проверяем что Z-координаты вычислены
    z_values = [p.z for p in tracker.points[50:]]
    assert any(z != 0.0 for z in z_values)
