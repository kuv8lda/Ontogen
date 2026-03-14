"""Tests for T-MEMORY-001 LLM Cache Management."""
import pytest
from unittest.mock import Mock, MagicMock, patch
from src.core.saiga_backend import SaigaBrain


@pytest.fixture
def mock_brain():
    """Create SaigaBrain with mocked model."""
    mock_model = Mock()
    mock_model.reset = Mock()
    
    brain = SaigaBrain.__new__(SaigaBrain)
    brain.model = mock_model
    brain.pretrained_path = "test_model.gguf"
    brain.n_ctx = 2000
    brain.quiet = True
    brain.generation_mode = 'safe'
    brain._log = None
    brain._last_context_hash = None
    
    return brain


def test_clear_cache_calls_reset(mock_brain):
    """clear_cache() should call model.reset()."""
    mock_brain.clear_cache()
    
    assert mock_brain.model.reset.called
    assert mock_brain.model.reset.call_count == 1


def test_clear_cache_no_model():
    """clear_cache() should handle None model gracefully."""
    brain = SaigaBrain.__new__(SaigaBrain)
    brain.model = None
    brain._log = None
    
    # Should not raise
    brain.clear_cache()


def test_clear_cache_reset_unavailable(mock_brain):
    """clear_cache() should handle missing reset() method."""
    del mock_brain.model.reset
    
    # Should not raise
    mock_brain.clear_cache()


def test_context_change_triggers_clear():
    """Context change should trigger cache clear."""
    brain = SaigaBrain.__new__(SaigaBrain)
    brain.model = Mock()
    brain.model.reset = Mock()
    brain._log = None
    brain._last_context_hash = None
    brain.pretrained_path = "test.gguf"
    brain.n_ctx = 2000
    brain.quiet = True
    brain.generation_mode = 'safe'
    
    # Mock _create_prompt and get_generation_params
    brain._create_prompt = Mock(return_value="prompt1")
    brain.get_generation_params = Mock(return_value={'max_tokens': 64})
    brain._clean_response = Mock(return_value="response")
    brain.debug_print_params = Mock()
    
    # Mock _safe_generate to return simple string
    with patch('src.core.saiga_backend._safe_generate', return_value="response"):
        # First call - no cache clear (first context)
        brain.think("observation1", "memory1")
        assert brain.model.reset.call_count == 0
        
        # Second call - same context, no clear
        brain.think("observation1", "memory1")
        assert brain.model.reset.call_count == 0
        
        # Third call - different context, should clear
        brain.think("observation2", "memory2")
        assert brain.model.reset.call_count == 1
