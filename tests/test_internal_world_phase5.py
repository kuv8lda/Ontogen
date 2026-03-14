"""
Tests for Internal World Phase 5: Extended Memory Bags (T-P4-049 Phase 5)
"""
import pytest
import numpy as np
from src.core.internal_world import MemoryPoint, TrajectoryTracker


def test_memory_point_add_visit():
    """Проверяет добавление записи посещения."""
    point = MemoryPoint(
        x=1.0, y=2.0,
        topic_text="Test topic",
        embedding=np.random.rand(768),
        timestamp=1000.0,
        point_id="p1"
    )
    
    state = {"arousal": 0.7, "trust": 0.6, "valence": 0.8, "curiosity": 0.5}
    point.add_visit(state)
    
    assert len(point.visit_history) == 1
    assert point.visit_history[0]["arousal"] == 0.7
    assert point.visit_history[0]["trust"] == 0.6
    assert "timestamp" in point.visit_history[0]


def test_memory_point_visit_history_rotation():
    """Проверяет ротацию visit_history при превышении 100 записей."""
    point = MemoryPoint(
        x=1.0, y=2.0,
        topic_text="Test topic",
        embedding=np.random.rand(768),
        timestamp=1000.0,
        point_id="p1"
    )
    
    # Добавляем 150 записей
    for i in range(150):
        state = {"arousal": float(i) / 150, "trust": 0.5, "valence": 0.5, "curiosity": 0.5}
        point.add_visit(state)
    
    # Должно остаться только 100 последних
    assert len(point.visit_history) == 100
    # Первая запись должна быть с arousal = 50/150
    assert point.visit_history[0]["arousal"] == pytest.approx(50.0 / 150, abs=0.01)


def test_memory_point_add_response():
    """Проверяет добавление ответа агента."""
    point = MemoryPoint(
        x=1.0, y=2.0,
        topic_text="Test topic",
        embedding=np.random.rand(768),
        timestamp=1000.0,
        point_id="p1"
    )
    
    state = {"arousal": 0.6, "trust": 0.7, "valence": 0.8}
    point.add_response("Test response", state, is_alternative=False)
    
    assert len(point.response_history) == 1
    assert point.response_history[0]["response"] == "Test response"
    assert point.response_history[0]["state"]["arousal"] == 0.6
    assert point.response_history[0]["is_alternative"] is False


def test_memory_point_response_history_rotation():
    """Проверяет ротацию response_history при превышении 100 записей."""
    point = MemoryPoint(
        x=1.0, y=2.0,
        topic_text="Test topic",
        embedding=np.random.rand(768),
        timestamp=1000.0,
        point_id="p1"
    )
    
    # Добавляем 120 ответов
    for i in range(120):
        state = {"arousal": 0.5, "trust": 0.5, "valence": 0.5}
        point.add_response(f"Response {i}", state)
    
    # Должно остаться только 100 последних
    assert len(point.response_history) == 100
    # Первый ответ должен быть "Response 20"
    assert point.response_history[0]["response"] == "Response 20"


def test_memory_point_get_all_alternatives():
    """Проверяет получение альтернативных ответов (max 3)."""
    point = MemoryPoint(
        x=1.0, y=2.0,
        topic_text="Test topic",
        embedding=np.random.rand(768),
        timestamp=1000.0,
        point_id="p1"
    )
    
    state = {"arousal": 0.5, "trust": 0.5, "valence": 0.5}
    
    # Добавляем 2 обычных и 5 альтернативных ответов
    point.add_response("Normal 1", state, is_alternative=False)
    point.add_response("Alt 1", state, is_alternative=True)
    point.add_response("Normal 2", state, is_alternative=False)
    point.add_response("Alt 2", state, is_alternative=True)
    point.add_response("Alt 3", state, is_alternative=True)
    point.add_response("Alt 4", state, is_alternative=True)
    point.add_response("Alt 5", state, is_alternative=True)
    
    alternatives = point.get_all_alternatives()
    
    # Должно вернуть только последние 3 альтернативы
    assert len(alternatives) == 3
    assert alternatives[0]["response"] == "Alt 3"
    assert alternatives[1]["response"] == "Alt 4"
    assert alternatives[2]["response"] == "Alt 5"


def test_memory_point_calculate_size():
    """Проверяет вычисление размера точки."""
    point = MemoryPoint(
        x=1.0, y=2.0,
        topic_text="Test topic",
        embedding=np.random.rand(768),
        timestamp=1000.0,
        point_id="p1"
    )
    
    # Начальный размер (без посещений и attachments)
    size = point.calculate_size()
    assert 0.0 <= size <= 1.0
    assert size == pytest.approx(0.0, abs=0.01)
    
    # Добавляем посещения
    point.visit_count = 5
    size = point.calculate_size()
    assert size > 0.0
    
    # Добавляем attachments
    point.attachments = [{"type": "insight", "content": "test"}] * 3
    size_with_attachments = point.calculate_size()
    assert size_with_attachments > size
    
    # Добавляем emotional trace
    point.emotional_trace = [(1000.0, 0.8)] * 10
    size_with_emotion = point.calculate_size()
    assert size_with_emotion > size_with_attachments


def test_memory_point_branch_links():
    """Проверяет хранение ссылок на альтернативные ветки."""
    point = MemoryPoint(
        x=1.0, y=2.0,
        topic_text="Test topic",
        embedding=np.random.rand(768),
        timestamp=1000.0,
        point_id="p1"
    )
    
    # Добавляем ссылки на ветки
    point.branch_links["alternative_1"] = "p1_alt1"
    point.branch_links["alternative_2"] = "p1_alt2"
    
    assert len(point.branch_links) == 2
    assert point.branch_links["alternative_1"] == "p1_alt1"


def test_trajectory_record_visit_with_state():
    """Проверяет запись посещения с состоянием."""
    tracker = TrajectoryTracker()
    
    # Добавляем точку
    embedding = np.random.rand(768)
    point = tracker.add_point("Test topic", embedding)
    
    # Записываем посещение с состоянием
    state = {"arousal": 0.7, "trust": 0.6, "valence": 0.8, "curiosity": 0.5}
    tracker.record_visit(point.point_id, state)
    
    # Проверяем что visit_history обновлён
    retrieved_point = tracker.get_point_by_id(point.point_id)
    assert len(retrieved_point.visit_history) == 1
    assert retrieved_point.visit_history[0]["arousal"] == 0.7
    
    # Проверяем что emotional_trace обновлён
    assert len(retrieved_point.emotional_trace) == 1
    assert retrieved_point.emotional_trace[0][1] == 0.7


def test_memory_point_response_truncation():
    """Проверяет обрезку длинных ответов до 200 символов."""
    point = MemoryPoint(
        x=1.0, y=2.0,
        topic_text="Test topic",
        embedding=np.random.rand(768),
        timestamp=1000.0,
        point_id="p1"
    )
    
    long_response = "A" * 300
    state = {"arousal": 0.5, "trust": 0.5, "valence": 0.5}
    point.add_response(long_response, state)
    
    # Ответ должен быть обрезан до 200 символов
    assert len(point.response_history[0]["response"]) == 200


def test_memory_point_emotional_trace_rotation():
    """Проверяет ротацию emotional_trace при превышении 100 записей."""
    tracker = TrajectoryTracker()
    
    embedding = np.random.rand(768)
    point = tracker.add_point("Test topic", embedding)
    
    # Добавляем 150 посещений с разным arousal
    for i in range(150):
        state = {"arousal": float(i) / 150, "trust": 0.5, "valence": 0.5, "curiosity": 0.5}
        tracker.record_visit(point.point_id, state)
    
    retrieved_point = tracker.get_point_by_id(point.point_id)
    
    # Должно остаться только 100 последних
    assert len(retrieved_point.emotional_trace) == 100
    # Первая запись должна быть с arousal = 50/150
    assert retrieved_point.emotional_trace[0][1] == pytest.approx(50.0 / 150, abs=0.01)
