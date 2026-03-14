"""Test T-MEMORY-005: MemoryCoordinator."""
import pytest
from unittest.mock import Mock, MagicMock
from src.core.memory_coordinator import MemoryCoordinator


def test_coordinator_initialization():
    """Coordinator should initialize with all 3 systems."""
    brain = Mock()
    memory = Mock()
    internal_world = Mock()
    
    coordinator = MemoryCoordinator(brain=brain, memory=memory, internal_world=internal_world)
    
    assert coordinator.brain is brain
    assert coordinator.memory is memory
    assert coordinator.internal_world is internal_world
    assert coordinator._sync_count == 0


def test_context_change_triggers_sync():
    """Context change should trigger sync of all systems."""
    brain = Mock()
    brain.clear_cache = Mock()
    memory = Mock()
    internal_world = Mock()
    
    coordinator = MemoryCoordinator(brain=brain, memory=memory, internal_world=internal_world)
    
    # First call - should sync
    result = coordinator.on_context_change("Context A", "Memory A")
    
    assert result["synced"] is True
    assert result["sync_count"] == 1
    assert brain.clear_cache.called


def test_same_context_no_sync():
    """Same context should NOT trigger sync."""
    brain = Mock()
    brain.clear_cache = Mock()
    memory = Mock()
    internal_world = Mock()
    
    coordinator = MemoryCoordinator(brain=brain, memory=memory, internal_world=internal_world)
    
    # First call
    coordinator.on_context_change("Same", "Same")
    first_count = brain.clear_cache.call_count
    
    # Second call with same context
    result = coordinator.on_context_change("Same", "Same")
    
    assert result["synced"] is False
    assert result["reason"] == "context_unchanged"
    assert brain.clear_cache.call_count == first_count  # No additional calls


def test_different_context_triggers_sync():
    """Different context should trigger sync."""
    brain = Mock()
    brain.clear_cache = Mock()
    memory = Mock()
    internal_world = Mock()
    
    coordinator = MemoryCoordinator(brain=brain, memory=memory, internal_world=internal_world)
    
    # First call
    coordinator.on_context_change("Context A", "Memory A")
    first_count = brain.clear_cache.call_count
    
    # Second call with different context
    result = coordinator.on_context_change("Context B", "Memory B")
    
    assert result["synced"] is True
    assert result["sync_count"] == 2
    assert brain.clear_cache.call_count > first_count


def test_get_unified_context():
    """Should retrieve context from all 3 systems."""
    brain = Mock()
    brain._last_context_hash = "some_hash"
    
    memory = Mock()
    memory.retrieve_memories = Mock(return_value=[{"id": "1", "text": "Memory 1"}])
    
    internal_world = Mock()
    internal_world.points = [Mock(id="point1")]
    
    coordinator = MemoryCoordinator(brain=brain, memory=memory, internal_world=internal_world)
    
    context = coordinator.get_unified_context("Test observation")
    
    assert "chromadb" in context
    assert "internal_world" in context
    assert "llm_cache" in context
    assert context["chromadb"]["count"] == 1
    assert context["internal_world"]["total_points"] == 1
    assert context["llm_cache"]["has_content"] is True


def test_get_stats():
    """Should return stats from all systems."""
    brain = Mock()
    memory = Mock()
    memory._collection = Mock()
    memory._collection.get = Mock(return_value={"ids": ["1", "2", "3"]})
    
    internal_world = Mock()
    internal_world.points = [Mock(), Mock()]
    
    coordinator = MemoryCoordinator(brain=brain, memory=memory, internal_world=internal_world)
    coordinator._sync_count = 5
    
    stats = coordinator.get_stats()
    
    assert stats["sync_count"] == 5
    assert stats["systems"]["chromadb"]["total_docs"] == 3
    assert stats["systems"]["internal_world"]["total_points"] == 2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
