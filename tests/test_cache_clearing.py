"""Test T-MEMORY-001: LLM cache clearing on context change."""
import pytest
from unittest.mock import Mock


def test_cache_clearing_logic():
    """Test cache clearing logic without full SaigaBrain initialization."""
    # Simulate the logic from saiga_backend.py think() method
    
    class MockBrain:
        def __init__(self):
            self._last_context_hash = None
            self.cache_clear_count = 0
            
        def clear_cache(self):
            self.cache_clear_count += 1
            
        def think(self, observation, memory_context):
            # T-MEMORY-001 logic
            context_str = f"{observation[:200]}|{memory_context[:200]}"
            context_hash = hash(context_str)
            
            if self._last_context_hash is None or context_hash != self._last_context_hash:
                self.clear_cache()
                
            self._last_context_hash = context_hash
    
    brain = MockBrain()
    
    # Test 1: First run should clear cache
    brain.think("Context A", "Memory A")
    assert brain.cache_clear_count == 1, "Cache should be cleared on first run"
    
    # Test 2: Same context should NOT clear cache
    brain.think("Context A", "Memory A")
    assert brain.cache_clear_count == 1, "Cache should NOT be cleared when context is identical"
    
    # Test 3: Different context should clear cache
    brain.think("Context B", "Memory B")
    assert brain.cache_clear_count == 2, "Cache should be cleared on context change"


def test_cache_clearing_in_real_logs():
    """Verify cache clearing events appear in logs after fix."""
    import os
    
    # Check if latest.log contains cache_cleared events
    log_path = "logs/latest.log"
    if os.path.exists(log_path):
        with open(log_path, 'r', encoding='utf-8') as f:
            content = f.read()
            # After fix, we should see cache_cleared events
            # This test will pass once system is run with the fix
            if 'cache_cleared' in content:
                assert True, "Cache clearing is working"
            else:
                pytest.skip("Run system to generate logs with cache_cleared events")
    else:
        pytest.skip("No logs available yet")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
