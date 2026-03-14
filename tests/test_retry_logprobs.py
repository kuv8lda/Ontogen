"""Test T-MEMORY-007: Verify logprobs preserved after retry."""
import pytest
import os
import sys

# Skip if model not available
MODEL_PATH = os.path.join('data', 'pretrained', 'model-q4_K.gguf')
if not os.path.exists(MODEL_PATH):
    pytest.skip(f"Model not found: {MODEL_PATH}", allow_module_level=True)

try:
    from src.core.saiga_backend import SaigaBrain
except Exception as e:
    pytest.skip(f"SaigaBrain not available: {e}", allow_module_level=True)


def test_retry_preserves_logprobs():
    """Verify that retry path preserves logprobs for surprise calculation."""
    brain = SaigaBrain(MODEL_PATH, n_ctx=512, quiet=True)
    
    # Generate with minimal prompt (may trigger retry)
    response = brain.think("Привет", step_id="test-retry-1")
    
    # Check that we got a response
    assert response, "Should generate non-empty response"
    
    # Check that surprise was computed (not None or empty)
    assert brain.last_surprise is not None, "Surprise should be computed"
    assert brain.last_surprise_source != 'none', f"Surprise source should not be 'none', got: {brain.last_surprise_source}"
    
    # Check that token count is non-zero
    assert hasattr(brain, 'last_tokens'), "Should have last_tokens attribute"
    if brain.last_tokens:
        assert len(brain.last_tokens) > 0, "Token count should be > 0"


def test_retry_token_metadata():
    """Verify token metadata is available after retry."""
    brain = SaigaBrain(MODEL_PATH, n_ctx=512, quiet=True)
    
    # Generate response
    response = brain.think("Тест", step_id="test-retry-2")
    
    assert response, "Should generate response"
    
    # Verify token metadata exists
    assert hasattr(brain, 'last_tokens'), "Should have last_tokens"
    assert hasattr(brain, 'last_surprise'), "Should have last_surprise"
    assert hasattr(brain, 'last_surprise_source'), "Should have last_surprise_source"
    
    # If tokens exist, surprise should be computed
    if brain.last_tokens and len(brain.last_tokens) > 0:
        assert brain.last_surprise is not None, "Surprise should be computed when tokens exist"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
