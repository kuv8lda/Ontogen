"""Tests for Topic Transition Smoothing (T-P4-053)"""
import pytest
import numpy as np
from src.core.topic_transition import TopicTransition, AdaptiveTransition


def test_start_transition():
    """Test starting a transition."""
    transition = TopicTransition(transition_steps=3)
    start = np.array([1.0, 0.0, 0.0])
    end = np.array([0.0, 1.0, 0.0])
    
    transition.start_transition(start, end)
    
    assert len(transition.transition_path) == 3
    assert transition.step_index == 0


def test_get_next_step():
    """Test getting transition steps."""
    transition = TopicTransition(transition_steps=2)
    start = np.array([1.0, 0.0, 0.0])
    end = np.array([0.0, 1.0, 0.0])
    
    transition.start_transition(start, end)
    
    step1 = transition.get_next_step()
    assert step1 is not None
    assert transition.step_index == 1
    
    step2 = transition.get_next_step()
    assert step2 is not None
    assert transition.step_index == 2
    
    step3 = transition.get_next_step()
    assert step3 is None  # Complete


def test_is_complete():
    """Test transition completion check."""
    transition = TopicTransition(transition_steps=1)
    start = np.array([1.0, 0.0, 0.0])
    end = np.array([0.0, 1.0, 0.0])
    
    transition.start_transition(start, end)
    assert not transition.is_complete()
    
    transition.get_next_step()
    assert transition.is_complete()


def test_get_progress():
    """Test progress tracking."""
    transition = TopicTransition(transition_steps=2)
    start = np.array([1.0, 0.0, 0.0])
    end = np.array([0.0, 1.0, 0.0])
    
    transition.start_transition(start, end)
    assert transition.get_progress() == 0.0
    
    transition.get_next_step()
    assert transition.get_progress() == 0.5
    
    transition.get_next_step()
    assert transition.get_progress() == 1.0


def test_adaptive_calculate_steps():
    """Test adaptive step calculation."""
    adaptive = AdaptiveTransition()
    
    # Close embeddings = fewer steps
    close_start = np.array([1.0, 0.0, 0.0])
    close_end = np.array([0.9, 0.1, 0.0])
    steps_close = adaptive.calculate_steps(close_start, close_end)
    
    # Far embeddings = more steps
    far_start = np.array([1.0, 0.0, 0.0])
    far_end = np.array([0.0, 1.0, 0.0])
    steps_far = adaptive.calculate_steps(far_start, far_end)
    
    assert steps_far > steps_close


def test_linear_path():
    """Test linear interpolation path."""
    adaptive = AdaptiveTransition()
    start = np.array([1.0, 0.0, 0.0])
    end = np.array([0.0, 1.0, 0.0])
    
    path = adaptive.create_smooth_path(start, end, steps=3, method="linear")
    
    assert len(path) == 3
    # Check intermediate points are normalized
    for point in path:
        assert abs(np.linalg.norm(point) - 1.0) < 0.01


def test_slerp_path():
    """Test SLERP interpolation path."""
    adaptive = AdaptiveTransition()
    start = np.array([1.0, 0.0, 0.0])
    end = np.array([0.0, 1.0, 0.0])
    
    path = adaptive.create_smooth_path(start, end, steps=3, method="slerp")
    
    assert len(path) == 3
    # SLERP maintains unit length
    for point in path:
        assert abs(np.linalg.norm(point) - 1.0) < 0.01


def test_slerp_close_vectors():
    """Test SLERP with very close vectors (fallback to linear)."""
    adaptive = AdaptiveTransition()
    start = np.array([1.0, 0.0, 0.0])
    end = np.array([1.0, 0.001, 0.0])
    end = end / np.linalg.norm(end)
    
    path = adaptive.create_smooth_path(start, end, steps=2, method="slerp")
    
    assert len(path) == 2
