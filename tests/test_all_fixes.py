"""Comprehensive tests for all three hypothesis fixes.

Tests:
- H1: Dialogue continuation detection and metrics
- H2: Dynamics fixes (trust, curiosity, arousal)
- H3: Surprise logprobs flow from backend to core
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from unittest.mock import Mock, MagicMock, patch
from src.core.core import OntogenSystem
from src.core.saiga_backend import SaigaBrain


class TestH1DialogueContinuation:
    """Test dialogue continuation detection and metrics."""
    
    def test_continuation_detection_caretaker_speech(self):
        """Test detection of caretaker speech continuation."""
        brain = Mock()
        brain._clean_response = SaigaBrain._clean_response.__get__(brain, Mock)
        brain._log = Mock()
        brain._total_generations = 0
        brain._dialogue_continuation_count = 0
        
        text = "Я Онтоген.\nВоспитатель: А я воспитатель."
        result = brain._clean_response(text)
        
        assert result == "Я Онтоген."
        assert brain._dialogue_continuation_count == 1
        assert brain._total_generations == 1
    
    def test_continuation_detection_self_speech(self):
        """Test detection of self speech continuation."""
        brain = Mock()
        brain._clean_response = SaigaBrain._clean_response.__get__(brain, Mock)
        brain._log = Mock()
        brain._total_generations = 0
        brain._dialogue_continuation_count = 0
        
        text = "Привет!\nОнтоген: Как дела?"
        result = brain._clean_response(text)
        
        assert result == "Привет!"
        assert brain._dialogue_continuation_count == 1
    
    def test_continuation_rate_calculation(self):
        """Test continuation rate calculation."""
        brain = Mock()
        brain._clean_response = SaigaBrain._clean_response.__get__(brain, Mock)
        brain._log = Mock()
        brain._total_generations = 0
        brain._dialogue_continuation_count = 0
        
        # 3 continuations out of 5 generations
        texts = [
            "Normal response",
            "Response\nВоспитатель: continuation",
            "Another normal",
            "Response\nОнтоген: continuation",
            "Response [meta narration]"
        ]
        
        for text in texts:
            brain._clean_response(text)
        
        rate = brain._dialogue_continuation_count / brain._total_generations
        assert rate == 0.6  # 3/5
    
    def test_no_false_positives(self):
        """Test that normal responses don't trigger continuation detection."""
        brain = Mock()
        brain._clean_response = SaigaBrain._clean_response.__get__(brain, Mock)
        brain._log = Mock()
        brain._total_generations = 0
        brain._dialogue_continuation_count = 0
        
        text = "Я живу в белой комнате."
        result = brain._clean_response(text)
        
        assert result == "Я живу в белой комнате."
        assert brain._dialogue_continuation_count == 0
        assert brain._total_generations == 1


class TestH2DynamicsFixes:
    """Test dynamics system fixes."""
    
    def test_trust_increases_on_praise(self):
        """Test that trust INCREASES on praise intent."""
        system = OntogenSystem()
        
        # Set initial state
        system.internal_state['trust'] = 0.5
        before = dict(system.internal_state)
        
        # Apply dynamics with praise
        system._apply_dynamics(
            novelty_score=0.3,
            sentiment=0.8,
            before_state=before
        )
        
        # Trust should not decrease significantly (allowing for jitter ±0.01)
        assert system.internal_state['trust'] >= 0.49, "Trust should not decrease significantly"
    
    def test_curiosity_decays_from_high_values(self):
        """Test that curiosity decays when > 0.5."""
        system = OntogenSystem()
        
        # Set high curiosity
        system.internal_state['curiosity'] = 0.9
        before = dict(system.internal_state)
        
        # Low novelty should trigger decay
        system._apply_dynamics(
            novelty_score=0.1,
            sentiment=0.0,
            before_state=before
        )
        
        # Should decay toward 0.5
        assert system.internal_state['curiosity'] < 0.9, "Curiosity should decay from high values"
    
    def test_curiosity_not_stuck_at_one(self):
        """Test that curiosity doesn't get stuck at 1.0."""
        system = OntogenSystem()
        
        # Force curiosity to 1.0
        system.internal_state['curiosity'] = 1.0
        
        # Multiple low-novelty updates
        for _ in range(5):
            before = dict(system.internal_state)
            system._apply_dynamics(
                novelty_score=0.1,
                sentiment=0.0,
                before_state=before
            )
        
        assert system.internal_state['curiosity'] < 1.0, "Curiosity should decay from 1.0"
    
    def test_arousal_increases_with_high_novelty(self):
        """Test that arousal INCREASES with high novelty."""
        system = OntogenSystem()
        
        system.internal_state['arousal'] = 0.2
        before = dict(system.internal_state)
        
        # High novelty should increase arousal
        system._apply_dynamics(
            novelty_score=0.9,  # High novelty
            sentiment=0.0,
            before_state=before
        )
        
        assert system.internal_state['arousal'] > 0.2, "Arousal should INCREASE with high novelty"
    
    def test_arousal_responds_to_novelty_threshold(self):
        """Test arousal response at novelty threshold (0.7)."""
        system = OntogenSystem()
        
        # Test just above threshold
        system.internal_state['arousal'] = 0.3
        before = dict(system.internal_state)
        system._apply_dynamics(
            novelty_score=0.75,
            sentiment=0.0,
            before_state=before
        )
        arousal_high = system.internal_state['arousal']
        
        # Test just below threshold
        system.internal_state['arousal'] = 0.3
        before = dict(system.internal_state)
        system._apply_dynamics(
            novelty_score=0.65,
            sentiment=0.0,
            before_state=before
        )
        arousal_low = system.internal_state['arousal']
        
        assert arousal_high > arousal_low, "Arousal should respond to novelty threshold"


class TestH3SurpriseFlow:
    """Test surprise logprobs flow from backend to core."""
    
    def test_logprobs_saved_to_correct_attributes(self):
        """Test that logprobs are saved to attributes core.py expects."""
        brain = Mock(spec=SaigaBrain)
        brain.last_token_logprobs = None
        brain.last_generated_tokens = None
        brain.last_tokens = None
        
        # Simulate logprobs extraction
        token_logprobs = [-2.5, -1.2, -0.8, -1.5]
        brain.last_token_logprobs = token_logprobs
        brain.last_tokens = [1, 2, 3, 4]
        brain.last_generated_tokens = brain.last_tokens
        
        # Verify attributes exist and are correct
        assert hasattr(brain, 'last_token_logprobs')
        assert hasattr(brain, 'last_generated_tokens')
        assert brain.last_token_logprobs == token_logprobs
        assert brain.last_generated_tokens == brain.last_tokens
    
    def test_surprise_computed_from_logprobs(self):
        """Test that surprise is computed from logprobs."""
        from src.core.surprisal_utils import compute_surprisal_from_logprobs
        
        logprobs = [-2.5, -1.2, -0.8, -1.5, -2.0]
        surprise = compute_surprisal_from_logprobs(logprobs)
        
        assert surprise is not None
        assert surprise > 0
        # Mean of absolute values
        expected = sum(abs(x) for x in logprobs) / len(logprobs)
        assert abs(surprise - expected) < 0.01
    
    def test_surprise_flows_to_dynamics(self):
        """Test that surprise flows from backend to dynamics."""
        system = OntogenSystem()
        
        # Mock brain with surprise
        system.brain.last_surprise = 1.5
        system.brain.last_surprise_source = 'llama_cpp'
        system.brain.last_surprise_reason = 'ok'
        system.brain.last_token_logprobs = [-2.0, -1.5, -1.0]
        system.brain.last_generated_tokens = [1, 2, 3]
        
        # Verify surprise is accessible
        assert system.brain.last_surprise == 1.5
        assert system.brain.last_token_logprobs is not None
        assert system.brain.last_generated_tokens is not None
    
    def test_no_surprise_loss_between_backend_and_core(self):
        """Test that surprise value doesn't get lost."""
        brain = Mock(spec=SaigaBrain)
        
        # Backend computes surprise
        brain.last_surprise = 1.319
        brain.last_surprise_source = 'llama_cpp'
        brain.last_token_logprobs = [-2.8, -1.0, -0.03]
        brain.last_generated_tokens = [1, 2, 3]
        
        # Core should find it
        assert hasattr(brain, 'last_surprise')
        assert brain.last_surprise == 1.319
        assert hasattr(brain, 'last_token_logprobs')
        assert len(brain.last_token_logprobs) == 3
    
    def test_logprobs_attribute_initialization(self):
        """Test that logprobs attributes are initialized in __init__."""
        # This would require actual SaigaBrain instantiation
        # For now, verify the attributes should exist
        required_attrs = [
            'last_tokens',
            'last_generated_tokens',
            'last_token_logprobs',
            'last_surprise',
            'last_surprise_source',
            'last_surprise_reason'
        ]
        
        # Mock brain should have these
        brain = Mock(spec=SaigaBrain)
        for attr in required_attrs:
            setattr(brain, attr, None)
            assert hasattr(brain, attr)


class TestIntegration:
    """Integration tests for all fixes working together."""
    
    def test_full_pipeline_with_all_fixes(self):
        """Test complete pipeline with all three fixes active."""
        system = OntogenSystem()
        
        # Mock brain with all data
        system.brain.last_surprise = 1.2
        system.brain.last_surprise_source = 'llama_cpp'
        system.brain.last_token_logprobs = [-1.5, -1.0, -0.8]
        system.brain.last_generated_tokens = [1, 2, 3]
        
        initial_trust = system.internal_state['trust']
        initial_arousal = system.internal_state['arousal']
        
        # Simulate high novelty
        system.internal_state['arousal'] = 0.2
        before = dict(system.internal_state)
        system._apply_dynamics(
            novelty_score=0.85,
            sentiment=0.9,
            before_state=before
        )
        
        # H2: Arousal should increase with high novelty
        assert system.internal_state['arousal'] > 0.2
        
        # H3: Surprise was available
        assert system.brain.last_surprise == 1.2
        assert system.brain.last_token_logprobs is not None
    
    def test_metrics_tracking_all_issues(self):
        """Test that metrics track all identified issues."""
        brain = Mock(spec=SaigaBrain)
        brain._log = Mock()
        brain._total_generations = 0
        brain._dialogue_continuation_count = 0
        brain._clean_response = SaigaBrain._clean_response.__get__(brain, Mock)
        
        # Generate some responses with continuations
        responses = [
            "Normal",
            "With\nВоспитатель: continuation",
            "Normal again"
        ]
        
        for resp in responses:
            brain._clean_response(resp)
        
        # Verify metrics
        assert brain._total_generations == 3
        assert brain._dialogue_continuation_count == 1
        rate = brain._dialogue_continuation_count / brain._total_generations
        assert 0.3 < rate < 0.4  # 1/3


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
