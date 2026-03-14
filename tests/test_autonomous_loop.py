"""
Tests for Autonomous Loop Module (T-AUTONOMOUS-005)
"""
import pytest
import time
from unittest.mock import Mock
from src.core.autonomous_loop import AutonomousLoop, AutonomousAction
from src.core.needs_system import NeedsSystem
from src.core.adaptive_goal_system import AdaptiveGoalSystem
from src.core.self_model import SelfModel
from src.core.metacognition import Metacognition


@pytest.fixture
def components():
    """Create component mocks."""
    needs = NeedsSystem()
    goals = AdaptiveGoalSystem()
    self_model = SelfModel()
    metacog = Metacognition()
    return needs, goals, self_model, metacog


@pytest.fixture
def loop(components):
    """Create autonomous loop."""
    return AutonomousLoop(*components)


def test_initialization(loop):
    """Test loop initialization."""
    assert loop.tick_count == 0
    assert len(loop.action_history) == 0
    assert loop.current_goal is None


def test_tick_increments_counter(loop):
    """Test tick increments counter."""
    loop.tick()
    assert loop.tick_count == 1
    
    loop.tick()
    assert loop.tick_count == 2


def test_tick_returns_action(loop):
    """Test tick returns action and state."""
    result = loop.tick()
    
    assert 'action' in result
    assert 'result' in result
    assert 'discomfort' in result
    assert 'monologue' in result


def test_action_recorded_in_history(loop):
    """Test actions are recorded."""
    loop.tick()
    loop.tick()
    
    assert len(loop.action_history) == 2


def test_action_types_probabilistic(loop):
    """Test action types are probabilistic."""
    action_types = set()
    
    for _ in range(50):
        result = loop.tick()
        action_types.add(result['action'].action_type)
    
    # Should have variety (probabilistic)
    assert len(action_types) >= 2


def test_decide_action_no_hard_thresholds(loop):
    """Test action decision is probabilistic, not threshold-based."""
    # Set specific needs
    loop.needs.needs['expression'] = 0.9
    loop.needs.needs['energy'] = 0.9
    
    # Run multiple times
    actions = [loop._decide_action(0.5, {}).action_type for _ in range(20)]
    
    # Should have 'create' but not exclusively (probabilistic)
    assert 'create' in actions
    assert len(set(actions)) > 1  # not deterministic


def test_execute_action_updates_history(loop):
    """Test action execution updates history."""
    action = AutonomousAction(
        timestamp=time.time(),
        action_type='explore',
        description='test'
    )
    
    result = loop._execute_action(action, {})
    
    assert action in loop.action_history
    assert 'success' in result


def test_execute_action_probabilistic_success(loop):
    """Test action success is probabilistic."""
    action = AutonomousAction(
        timestamp=time.time(),
        action_type='explore',
        description='test'
    )
    
    results = [loop._execute_action(action, {})['success'] for _ in range(30)]
    
    # Should have mix of success/failure
    assert True in results
    assert False in results


def test_update_self_records_behavior(loop):
    """Test self-update records behavior."""
    action = AutonomousAction(
        timestamp=time.time(),
        action_type='create',
        description='test'
    )
    result = {'success': True, 'energy_cost': 0.05, 'satisfaction': 0.1}
    
    initial_behaviors = len(loop.self_model.behavior_history)
    loop._update_self(action, result)
    
    assert len(loop.self_model.behavior_history) > initial_behaviors


def test_update_self_records_thought(loop):
    """Test self-update records thought."""
    action = AutonomousAction(
        timestamp=time.time(),
        action_type='reflect',
        description='test'
    )
    result = {'success': True, 'energy_cost': 0.05, 'satisfaction': 0.1}
    
    initial_thoughts = len(loop.metacognition.thought_history)
    loop._update_self(action, result)
    
    assert len(loop.metacognition.thought_history) > initial_thoughts


def test_internal_monologue_generation(loop):
    """Test internal monologue generation."""
    loop.tick()
    monologue = loop.internal_monologue()
    
    assert isinstance(monologue, str)
    assert len(monologue) > 0


def test_internal_monologue_includes_state(loop):
    """Test monologue includes state information."""
    loop.current_goal = {'description': 'test goal', 'id': '123'}
    monologue = loop.internal_monologue()
    
    # Should mention goal or discomfort
    assert 'цель' in monologue or 'дискомфорт' in monologue


def test_get_autonomous_state(loop):
    """Test autonomous state retrieval."""
    loop.tick()
    loop.tick()
    
    state = loop.get_autonomous_state()
    
    assert state['tick_count'] == 2
    assert state['action_count'] == 2
    assert 'success_rate' in state
    assert 'action_distribution' in state


def test_success_rate_calculation(loop):
    """Test success rate calculation."""
    # Force some successes and failures
    for i in range(10):
        action = AutonomousAction(
            timestamp=time.time(),
            action_type='test',
            description='test',
            success=(i % 2 == 0)  # 50% success
        )
        loop.action_history.append(action)
    
    state = loop.get_autonomous_state()
    assert 0.4 < state['success_rate'] < 0.6


def test_should_pause_every_n_ticks(loop):
    """Test pause trigger every N ticks."""
    assert not loop.should_pause(pause_every=3)  # tick 0
    
    loop.tick()
    assert not loop.should_pause(pause_every=3)  # tick 1
    
    loop.tick()
    assert not loop.should_pause(pause_every=3)  # tick 2
    
    loop.tick()
    assert loop.should_pause(pause_every=3)  # tick 3


def test_goal_formation_probabilistic(loop):
    """Test goal formation is probabilistic."""
    loop.needs.needs['expression'] = 0.2  # high discomfort
    
    goals_formed = 0
    for _ in range(20):
        result = loop.tick(context={'memory': [], 'llm': None})
        if result['current_goal']:
            goals_formed += 1
    
    # Should form some goals but not always (probabilistic)
    assert 0 < goals_formed < 20


def test_goal_completion_probabilistic(loop):
    """Test goal completion is probabilistic."""
    loop.current_goal = {'id': '123', 'description': 'test', 'progress': 0.8}
    
    completions = [loop._goal_completed() for _ in range(30)]
    
    # Should have mix of completed/not completed
    assert True in completions
    assert False in completions


def test_action_distribution_reflects_needs(loop):
    """Test action distribution reflects needs."""
    # Set high expression need
    loop.needs.needs['expression'] = 0.2  # low = high need
    loop.needs.needs['energy'] = 0.9
    
    actions = []
    for _ in range(30):
        result = loop.tick()
        actions.append(result['action'].action_type)
    
    # Should have more 'create' actions (but not exclusively)
    create_count = actions.count('create')
    assert create_count > 5  # significant but not deterministic


def test_rest_action_restores_energy(loop):
    """Test rest action has negative energy cost (restoration)."""
    action = AutonomousAction(
        timestamp=time.time(),
        action_type='rest',
        description='test'
    )
    
    result = loop._execute_action(action, {})
    assert result['energy_cost'] < 0  # negative = restoration


def test_action_has_goal_reference(loop):
    """Test action references current goal if exists."""
    loop.current_goal = {'id': 'goal123', 'description': 'test'}
    
    result = loop.tick()
    action = result['action']
    
    assert action.goal_id == 'goal123'


def test_no_external_input_required(loop):
    """Test loop runs without external input."""
    # Should not raise error with empty context
    result = loop.tick(context={})
    
    assert 'action' in result
    assert result['action'] is not None
