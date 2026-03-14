"""Tests for AdaptiveGoalSystem (T-AUTONOMOUS-002)"""
import pytest
import random
from src.core.adaptive_goal_system import AdaptiveGoalSystem


def test_initialization():
    """System starts with no current goal."""
    goals = AdaptiveGoalSystem()
    assert goals.current_goal is None
    assert len(goals.goal_history) == 0


def test_probabilistic_goal_formation():
    """Goal formation is probabilistic, not deterministic."""
    goals = AdaptiveGoalSystem()
    random.seed(42)
    
    # Low discomfort → low probability
    results_low = [goals.maybe_form_goal(0.1, [], 'energy') for _ in range(100)]
    formed_low = sum(1 for r in results_low if r is not None)
    
    # High discomfort → high probability
    results_high = [goals.maybe_form_goal(0.9, [], 'energy') for _ in range(100)]
    formed_high = sum(1 for r in results_high if r is not None)
    
    assert formed_high > formed_low


def test_goal_structure():
    """Generated goal has required fields."""
    goals = AdaptiveGoalSystem()
    random.seed(42)
    
    # Force goal generation (discomfort=1.0 gives 50% chance, retry until success)
    goal = None
    for _ in range(10):
        goal = goals.maybe_form_goal(1.0, [], 'expression')
        if goal:
            break
    
    assert goal is not None
    assert 'text' in goal
    assert 'need' in goal
    assert 'complexity' in goal
    assert 'duration' in goal
    assert 'created_at' in goal
    assert 'progress' in goal


def test_fallback_goals():
    """Fallback goals work without LLM."""
    goals = AdaptiveGoalSystem()
    
    goal = goals._generate_goal('energy', [], llm=None)
    
    assert 'восстановить силы' in goal['text'].lower()
    assert goal['need'] == 'energy'


def test_complexity_estimation():
    """Complexity is estimated from goal text."""
    goals = AdaptiveGoalSystem()
    
    simple = goals._estimate_complexity('Отдохнуть')
    complex = goals._estimate_complexity('Создать детальный план изучения окружения и построить карту')
    
    assert simple < complex
    assert 0.0 <= simple <= 1.0
    assert 0.0 <= complex <= 1.0


def test_duration_estimation():
    """Duration is estimated from complexity."""
    goals = AdaptiveGoalSystem()
    
    assert goals._estimate_duration(0.2) == 'short'
    assert goals._estimate_duration(0.5) == 'medium'
    assert goals._estimate_duration(0.9) == 'long'


def test_progress_evaluation():
    """Progress is evaluated based on need satisfaction."""
    goals = AdaptiveGoalSystem()
    
    goal = goals._generate_goal('energy', [], llm=None)
    
    state_low = {'needs': {'energy': 0.3}}
    state_high = {'needs': {'energy': 0.9}}
    
    progress_low = goals.evaluate_goal_progress(goal, state_low)
    progress_high = goals.evaluate_goal_progress(goal, state_high)
    
    assert progress_high > progress_low


def test_goal_achievement_probabilistic():
    """Goal achievement is probabilistic, not threshold-based."""
    goals = AdaptiveGoalSystem()
    random.seed(42)
    
    goal = {'progress': 0.85}
    
    # Should achieve sometimes but not always
    results = [goals.is_goal_achieved(goal, threshold=0.8) for _ in range(100)]
    achieved_count = sum(results)
    
    assert 0 < achieved_count < 100  # Probabilistic


def test_goal_abandonment():
    """Can abandon current goal."""
    goals = AdaptiveGoalSystem()
    
    goal = goals._generate_goal('energy', [], llm=None)
    assert goals.current_goal is not None
    
    goals.abandon_goal(reason='test')
    assert goals.current_goal is None
    assert goal['abandoned'] is True


def test_goal_history():
    """Goal history is maintained."""
    goals = AdaptiveGoalSystem()
    random.seed(42)
    
    goals.maybe_form_goal(1.0, [], 'energy')
    goals.maybe_form_goal(1.0, [], 'expression')
    
    assert len(goals.goal_history) >= 1


def test_no_hard_thresholds():
    """System uses probabilities, not hard thresholds."""
    goals = AdaptiveGoalSystem()
    random.seed(42)
    
    # Even low discomfort can form goals (with low probability)
    results = [goals.maybe_form_goal(0.2, [], 'energy') for _ in range(1000)]
    formed = sum(1 for r in results if r is not None)
    
    assert formed > 0  # Some goals formed even at low discomfort
    assert formed < 500  # But not many


def test_different_needs_different_goals():
    """Different needs produce different goals."""
    goals = AdaptiveGoalSystem()
    
    goal_energy = goals._generate_goal('energy', [], llm=None)
    goal_expression = goals._generate_goal('expression', [], llm=None)
    
    assert goal_energy['text'] != goal_expression['text']
    assert goal_energy['need'] == 'energy'
    assert goal_expression['need'] == 'expression'
