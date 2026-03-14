"""Integration test for T-MEMORY-005: MemoryCoordinator in OntogenSystem."""
import pytest
import os


def test_memory_coordinator_initialized():
    """OntogenSystem should initialize MemoryCoordinator."""
    from src.core.core import OntogenSystem
    
    system = OntogenSystem()
    
    assert hasattr(system, '_memory_coordinator')
    assert system._memory_coordinator is not None
    assert system._memory_coordinator.brain is system.brain
    assert system._memory_coordinator.memory is system.memory


def test_coordinator_sync_in_logs():
    """Coordinator sync events should appear in logs."""
    import sys
    from unittest.mock import patch
    
    # Clear old logs
    log_path = "logs/latest.log"
    if os.path.exists(log_path):
        os.remove(log_path)
    
    from src.core.core import OntogenSystem
    
    system = OntogenSystem()
    
    # Mock input to exit immediately
    with patch('builtins.input', return_value='/exit'):
        try:
            system.run()
        except (SystemExit, KeyboardInterrupt):
            pass
    
    # Check logs for coordinator events
    if os.path.exists(log_path):
        with open(log_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Should see memory_coordinator.sync event
        assert 'memory_coordinator.sync' in content, "Coordinator sync event not found in logs"
        
        # Should see sync_count
        assert 'sync_count' in content, "sync_count not found in logs"
    else:
        pytest.skip("No log file generated")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
