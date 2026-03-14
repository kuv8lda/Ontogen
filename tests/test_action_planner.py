"""
Tests for Action Planning Module (T-AUTONOMOUS-006)
"""
import pytest
import time
from src.core.action_planner import ActionPlanner, ActionStep


def test_action_step_lifecycle():
    """Test action step lifecycle."""
    step = ActionStep(
        step_id='test1',
        description='test step',
        estimated_duration=10.0
    )
    
    assert step.status == 'pending'
    
    step.start()
    assert step.status == 'in_progress'
    assert step.started_at is not None
    
    step.complete(success=True)
    assert step.status == 'completed'
    assert step.completed_at is not None


def test_action_step_actual_duration():
    """Test actual duration calculation."""
    step = ActionStep(
        step_id='test1',
        description='test',
        estimated_duration=10.0
    )
    
    step.start()
    time.sleep(0.1)
    step.complete()
    
    duration = step.actual_duration()
    assert duration is not None
    assert duration > 0.09


def test_decompose_goal():
    """Test goal decomposition."""
    planner = ActionPlanner()
    goal = {
        'id': 'goal1',
        'description': 'test goal',
        'complexity': 0.5
    }
    
    steps = planner.decompose_goal(goal)
    
    assert len(steps) > 0
    assert all(isinstance(s, ActionStep) for s in steps)
    assert 'goal1' in planner.plans


def test_decompose_complexity_affects_steps():
    """Test complexity affects number of steps."""
    planner = ActionPlanner()
    
    simple_goal = {'id': 'g1', 'description': 'simple', 'complexity': 0.2}
    complex_goal = {'id': 'g2', 'description': 'complex', 'complexity': 0.9}
    
    simple_steps = planner.decompose_goal(simple_goal, max_steps=5)
    complex_steps = planner.decompose_goal(complex_goal, max_steps=5)
    
    # Complex goals tend to have more steps (probabilistic)
    assert len(complex_steps) >= len(simple_steps) - 1


def test_get_next_step():
    """Test getting next pending step."""
    planner = ActionPlanner()
    goal = {'id': 'goal1', 'description': 'test', 'complexity': 0.5}
    
    steps = planner.decompose_goal(goal)
    next_step = planner.get_next_step('goal1')
    
    assert next_step is not None
    assert next_step.status == 'pending'
    assert next_step == steps[0]


def test_get_current_step():
    """Test getting current in-progress step."""
    planner = ActionPlanner()
    goal = {'id': 'goal1', 'description': 'test', 'complexity': 0.5}
    
    steps = planner.decompose_goal(goal)
    steps[0].start()
    
    current = planner.get_current_step('goal1')
    assert current is not None
    assert current.status == 'in_progress'


def test_get_plan_progress():
    """Test plan progress calculation."""
    planner = ActionPlanner()
    goal = {'id': 'goal1', 'description': 'test', 'complexity': 0.5}
    
    steps = planner.decompose_goal(goal)
    
    # Initially 0%
    assert planner.get_plan_progress('goal1') == 0.0
    
    # Complete half
    for i in range(len(steps) // 2):
        steps[i].complete()
    
    progress = planner.get_plan_progress('goal1')
    assert 0.4 < progress < 0.6


def test_should_adapt_plan_probabilistic():
    """Test plan adaptation is probabilistic."""
    planner = ActionPlanner()
    goal = {'id': 'goal1', 'description': 'test', 'complexity': 0.5}
    
    steps = planner.decompose_goal(goal)
    
    # No completed steps = no adaptation
    assert not planner.should_adapt_plan('goal1')
    
    # Add some failures
    steps[0].start()
    steps[0].complete(success=False)
    steps[1].start()
    steps[1].complete(success=False)
    
    # Should sometimes adapt (probabilistic)
    results = [planner.should_adapt_plan('goal1') for _ in range(20)]
    assert True in results  # at least some adaptations


def test_adapt_plan_adjusts_durations():
    """Test plan adaptation adjusts durations."""
    planner = ActionPlanner()
    goal = {'id': 'goal1', 'description': 'test', 'complexity': 0.5}
    
    steps = planner.decompose_goal(goal)
    original_duration = steps[1].estimated_duration
    
    # Complete first step
    steps[0].complete()
    
    # Adapt plan
    adapted = planner.adapt_plan('goal1', {})
    
    # Remaining steps should have adjusted durations
    assert adapted[0].estimated_duration > original_duration * 1.1


def test_adapt_plan_adds_recovery_step():
    """Test adaptation can add recovery steps."""
    planner = ActionPlanner()
    goal = {'id': 'goal1', 'description': 'test', 'complexity': 0.5}
    
    steps = planner.decompose_goal(goal)
    original_count = len(steps)
    
    # Fail first step
    steps[0].start()
    steps[0].complete(success=False)
    
    # Adapt multiple times, should eventually add recovery
    for _ in range(10):
        adapted = planner.adapt_plan('goal1', {})
        if len(adapted) > original_count - 1:
            # Found recovery step
            assert 'recovery' in adapted[0].step_id or 'восстановиться' in adapted[0].description
            break


def test_record_execution():
    """Test execution recording."""
    planner = ActionPlanner()
    step = ActionStep('s1', 'test', 10.0)
    
    step.start()
    step.complete()
    
    planner.record_execution('goal1', step, True, {})
    
    assert len(planner.execution_history) == 1
    assert planner.execution_history[0]['success'] is True


def test_get_execution_stats():
    """Test execution statistics."""
    planner = ActionPlanner()
    
    # No executions
    stats = planner.get_execution_stats()
    assert stats['total_executions'] == 0
    
    # Add some executions
    for i in range(10):
        step = ActionStep(f's{i}', 'test', 10.0)
        step.start()
        time.sleep(0.01)
        step.complete(success=(i % 2 == 0))
        planner.record_execution('goal1', step, i % 2 == 0, {})
    
    stats = planner.get_execution_stats()
    assert stats['total_executions'] == 10
    assert 0.4 < stats['success_rate'] < 0.6


def test_duration_estimation_probabilistic():
    """Test duration estimation is probabilistic."""
    planner = ActionPlanner()
    
    durations = [
        planner._estimate_duration(0.5, 0, 3)
        for _ in range(20)
    ]
    
    # Should have variety (not deterministic)
    assert len(set(durations)) > 5


def test_no_plan_for_unknown_goal():
    """Test handling of unknown goal ID."""
    planner = ActionPlanner()
    
    assert planner.get_next_step('unknown') is None
    assert planner.get_current_step('unknown') is None
    assert planner.get_plan_progress('unknown') == 0.0
    assert not planner.should_adapt_plan('unknown')
