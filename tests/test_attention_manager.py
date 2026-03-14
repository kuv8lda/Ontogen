"""Tests for T-NATURAL-005: Attention Manager."""
import pytest
from src.core.attention_manager import AttentionManager


def test_base_capacity():
    """Базовая ёмкость внимания."""
    manager = AttentionManager(base_capacity=5)
    state = {"arousal": 0.5, "curiosity": 0.5}
    
    capacity = manager.calculate_attention_capacity(state)
    assert 4 <= capacity <= 7


def test_high_arousal_narrows_focus():
    """Высокое возбуждение сужает фокус."""
    manager = AttentionManager(base_capacity=5)
    
    state_low = {"arousal": 0.2, "curiosity": 0.5}
    state_high = {"arousal": 0.9, "curiosity": 0.5}
    
    capacity_low = manager.calculate_attention_capacity(state_low)
    capacity_high = manager.calculate_attention_capacity(state_high)
    
    assert capacity_high < capacity_low


def test_high_curiosity_expands_focus():
    """Высокое любопытство расширяет фокус."""
    manager = AttentionManager(base_capacity=5)
    
    state_low = {"arousal": 0.5, "curiosity": 0.2}
    state_high = {"arousal": 0.5, "curiosity": 0.9}
    
    capacity_low = manager.calculate_attention_capacity(state_low)
    capacity_high = manager.calculate_attention_capacity(state_high)
    
    assert capacity_high > capacity_low


def test_capacity_bounds():
    """Ёмкость ограничена [2, 10]."""
    manager = AttentionManager(base_capacity=5)
    
    # Экстремально низкие значения
    state_min = {"arousal": 0.0, "curiosity": 0.0}
    capacity_min = manager.calculate_attention_capacity(state_min)
    assert capacity_min >= 2
    
    # Экстремально высокие значения
    state_max = {"arousal": 0.0, "curiosity": 1.5}
    capacity_max = manager.calculate_attention_capacity(state_max)
    assert capacity_max <= 10


def test_filter_memories_by_capacity():
    """Фильтрация по ёмкости внимания."""
    manager = AttentionManager(base_capacity=3)
    
    memories = [
        {"id": f"mem{i}", "relevance": 0.5, "metadata": {}} 
        for i in range(10)
    ]
    
    state = {"arousal": 0.5, "curiosity": 0.5}
    filtered = manager.filter_memories(memories, "query", state)
    
    # Должно быть ≤ capacity
    capacity = manager.calculate_attention_capacity(state)
    assert len(filtered) <= capacity


def test_emotional_weight_attracts_attention():
    """Эмоциональная значимость привлекает внимание."""
    manager = AttentionManager(base_capacity=5)
    
    memories = [
        {"id": "neutral", "relevance": 0.5, "metadata": {"valence": 0.5}},
        {"id": "emotional", "relevance": 0.5, "metadata": {"valence": 0.9}}
    ]
    
    state = {"arousal": 0.8, "curiosity": 0.5}
    filtered = manager.filter_memories(memories, "query", state)
    
    # Эмоциональное должно быть выше
    if len(filtered) > 0:
        assert filtered[0]["id"] == "emotional"


def test_ignore_topic():
    """Игнорирование тем."""
    manager = AttentionManager(base_capacity=5)
    manager.ignore_topic("boring")
    
    memories = [
        {"id": "mem1", "relevance": 0.8, "metadata": {"topic": "interesting"}},
        {"id": "mem2", "relevance": 0.9, "metadata": {"topic": "boring"}}
    ]
    
    state = {"arousal": 0.5, "curiosity": 0.5}
    filtered = manager.filter_memories(memories, "query", state)
    
    # boring должно быть отфильтровано
    assert all(m["id"] != "mem2" for m in filtered)


def test_clear_ignored():
    """Очистка игнорируемых тем."""
    manager = AttentionManager(base_capacity=5)
    manager.ignore_topic("topic1")
    manager.ignore_topic("topic2")
    
    assert len(manager.ignored_topics) == 2
    
    manager.clear_ignored()
    
    assert len(manager.ignored_topics) == 0


def test_novelty_attracts_attention():
    """Новизна привлекает внимание."""
    manager = AttentionManager(base_capacity=5)
    
    memories = [
        {"id": "old", "relevance": 0.5, "novelty": 0.1, "metadata": {}},
        {"id": "novel", "relevance": 0.5, "novelty": 0.9, "metadata": {}}
    ]
    
    state = {"arousal": 0.5, "curiosity": 0.5}
    filtered = manager.filter_memories(memories, "query", state)
    
    # Новое должно быть выше
    if len(filtered) > 0:
        assert filtered[0]["id"] == "novel"
