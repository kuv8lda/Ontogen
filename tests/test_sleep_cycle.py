"""Tests for T-NATURAL-004: Sleep Cycle & Consolidation."""
import pytest
from src.core.sleep_cycle import SleepCycle
from src.core.memory_decay import MemoryDecayTracker


def test_should_sleep_after_n_cycles():
    """Сон наступает после N циклов."""
    cycle = SleepCycle(sleep_every_n_cycles=10)
    state = {"arousal": 0.5, "curiosity": 0.5}
    
    # Первые 9 циклов — не спим
    for _ in range(9):
        assert cycle.should_sleep(state) is False
    
    # 10-й цикл — спим
    assert cycle.should_sleep(state) is True


def test_early_sleep_on_exhaustion():
    """Ранний сон при истощении."""
    cycle = SleepCycle(sleep_every_n_cycles=100)
    state = {"arousal": 0.1, "curiosity": 0.15}
    
    # Истощение триггерит ранний сон
    assert cycle.should_sleep(state) is True


def test_no_early_sleep_when_active():
    """Нет раннего сна при активности."""
    cycle = SleepCycle(sleep_every_n_cycles=100)
    state = {"arousal": 0.5, "curiosity": 0.6}
    
    # Активное состояние — не спим
    assert cycle.should_sleep(state) is False


def test_emotional_reset():
    """Эмоциональная перезагрузка во время сна."""
    cycle = SleepCycle(sleep_every_n_cycles=10)
    
    state = {
        "arousal": 0.9,
        "curiosity": 0.2,
        "mood": 0.8
    }
    
    cycle._emotional_reset(state)
    
    assert state["arousal"] == 0.3
    assert state["curiosity"] == 0.5
    assert 0.5 < state["mood"] < 0.8  # Регрессия к среднему


def test_consolidate_memory_boosts_important():
    """Консолидация повышает важность."""
    cycle = SleepCycle(sleep_every_n_cycles=10)
    decay_tracker = MemoryDecayTracker()
    
    # Mock memory
    class MockMemory:
        def get_recent_memories(self, n):
            return [
                {"id": "mem1", "metadata": {"importance": 0.8}},
                {"id": "mem2", "metadata": {"importance": 0.5}}
            ]
    
    memory = MockMemory()
    state = {"arousal": 0.5, "curiosity": 0.5}
    
    stats = cycle.consolidate_memory(memory, state, decay_tracker)
    
    assert stats["consolidated_count"] == 1  # Только mem1 (importance > 0.7)
    assert "mem1" in decay_tracker.importance_boost


def test_consolidate_memory_forgets_unimportant():
    """Консолидация забывает неважное."""
    cycle = SleepCycle(sleep_every_n_cycles=10)
    decay_tracker = MemoryDecayTracker(half_life_days=0.001)
    
    # Симулируем старое воспоминание
    decay_tracker.record_access("mem_old")
    decay_tracker.last_access["mem_old"] -= 1000
    
    # Mock memory
    class MockMemory:
        def get_recent_memories(self, n):
            return []
        
        def get_all_memories(self):
            return [{"id": "mem_old", "metadata": {"importance": 0.3}}]
    
    memory = MockMemory()
    state = {"arousal": 0.5, "curiosity": 0.5}
    
    stats = cycle.consolidate_memory(memory, state, decay_tracker)
    
    assert stats["forgotten_count"] >= 1


def test_cycles_counter_resets():
    """Счётчик циклов сбрасывается после сна."""
    cycle = SleepCycle(sleep_every_n_cycles=10)
    
    # Mock memory
    class MockMemory:
        def get_recent_memories(self, n):
            return []
    
    memory = MockMemory()
    state = {"arousal": 0.5, "curiosity": 0.5}
    
    # Доводим до сна
    for _ in range(10):
        cycle.should_sleep(state)
    
    assert cycle.cycles_since_sleep == 10
    
    # Спим
    cycle.consolidate_memory(memory, state)
    
    assert cycle.cycles_since_sleep == 0


def test_get_stats():
    """Статистика sleep cycle корректна."""
    cycle = SleepCycle(sleep_every_n_cycles=10)
    state = {"arousal": 0.5, "curiosity": 0.5}
    
    # 3 цикла
    for _ in range(3):
        cycle.should_sleep(state)
    
    stats = cycle.get_stats()
    
    assert stats["cycles_since_sleep"] == 3
    assert stats["next_sleep_in"] == 7
    assert stats["total_sleep_cycles"] == 0
