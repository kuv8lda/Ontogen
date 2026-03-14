"""
Tests for Autonomous Integration (T-AUTONOMOUS-009)
"""
import pytest
import os
from unittest.mock import Mock
from src.core.autonomous_integration import init_autonomous_components, run_autonomous_tick


def test_init_components_disabled():
    """Test components not initialized when disabled."""
    os.environ['ONT_AUTONOMOUS_MODE_ENABLE'] = '0'
    
    system = Mock()
    components = init_autonomous_components(system)
    
    assert components == {}


def test_init_components_enabled():
    """Test components initialized when enabled."""
    os.environ['ONT_AUTONOMOUS_MODE_ENABLE'] = '1'
    
    system = Mock()
    components = init_autonomous_components(system)
    
    assert 'needs' in components
    assert 'goals' in components
    assert 'self_model' in components
    assert 'metacognition' in components
    assert 'planner' in components
    assert 'creative' in components
    assert 'loop' in components


def test_run_tick_no_components():
    """Test tick with no components returns empty."""
    system = Mock()
    result = run_autonomous_tick(system, {})
    
    assert result == {}


def test_run_tick_with_components():
    """Test tick with components executes."""
    os.environ['ONT_AUTONOMOUS_MODE_ENABLE'] = '1'
    
    system = Mock()
    system.internal_state = {
        'creative_drive': 0.6,
        'arousal': 0.4,
        'curiosity': 0.7,
        'trust': 0.5,
        'valence': 0.5
    }
    system.memory = Mock()
    system.memory.get_recent_memories = Mock(return_value=[])
    
    components = init_autonomous_components(system)
    result = run_autonomous_tick(system, components)
    
    assert 'action' in result
    assert 'monologue' in result


def test_integration_updates_needs():
    """Test integration updates needs from internal state."""
    os.environ['ONT_AUTONOMOUS_MODE_ENABLE'] = '1'
    
    system = Mock()
    system.internal_state = {
        'creative_drive': 0.3,
        'arousal': 0.8,
        'curiosity': 0.5,
        'trust': 0.5,
        'valence': 0.5
    }
    system.memory = Mock()
    system.memory.get_recent_memories = Mock(return_value=[])
    
    components = init_autonomous_components(system)
    run_autonomous_tick(system, components)
    
    # Needs should be updated from state (expression = 1 - creative_drive)
    assert 0.68 < components['needs'].needs['expression'] < 0.72  # 1.0 - 0.3
    assert 0.18 < components['needs'].needs['energy'] < 0.22  # 1.0 - 0.8


def test_integration_creates_works():
    """Test integration can create creative works."""
    os.environ['ONT_AUTONOMOUS_MODE_ENABLE'] = '1'
    
    system = Mock()
    system.internal_state = {
        'creative_drive': 0.9,
        'arousal': 0.3,
        'curiosity': 0.9,
        'trust': 0.5,
        'valence': 0.5
    }
    system.memory = Mock()
    system.memory.get_recent_memories = Mock(return_value=[])
    
    components = init_autonomous_components(system)
    
    # Run multiple ticks to trigger creation
    created = False
    for _ in range(20):
        result = run_autonomous_tick(system, components)
        if 'creative_work' in result:
            created = True
            break
            
    # Should create at least once with high drive
    assert created


def test_components_persist_across_ticks():
    """Test components persist state across ticks."""
    os.environ['ONT_AUTONOMOUS_MODE_ENABLE'] = '1'
    
    system = Mock()
    system.internal_state = {
        'creative_drive': 0.5,
        'arousal': 0.3,
        'curiosity': 0.5,
        'trust': 0.5,
        'valence': 0.5
    }
    system.memory = Mock()
    system.memory.get_recent_memories = Mock(return_value=[])
    
    components = init_autonomous_components(system)
    
    # First tick
    result1 = run_autonomous_tick(system, components)
    tick1 = components['loop'].tick_count
    
    # Second tick
    result2 = run_autonomous_tick(system, components)
    tick2 = components['loop'].tick_count
    
    # Tick count should increment
    assert tick2 == tick1 + 1


def test_monologue_includes_state():
    """Test monologue includes internal state."""
    os.environ['ONT_AUTONOMOUS_MODE_ENABLE'] = '1'
    
    system = Mock()
    system.internal_state = {
        'creative_drive': 0.5,
        'arousal': 0.3,
        'curiosity': 0.5,
        'trust': 0.5,
        'valence': 0.5
    }
    system.memory = Mock()
    system.memory.get_recent_memories = Mock(return_value=[])
    
    components = init_autonomous_components(system)
    result = run_autonomous_tick(system, components)
    
    monologue = result.get('monologue', '')
    assert isinstance(monologue, str)
    assert len(monologue) > 0


def test_action_types_vary():
    """Test action types vary across ticks."""
    os.environ['ONT_AUTONOMOUS_MODE_ENABLE'] = '1'
    
    system = Mock()
    system.internal_state = {
        'creative_drive': 0.5,
        'arousal': 0.5,
        'curiosity': 0.5,
        'trust': 0.5,
        'valence': 0.5
    }
    system.memory = Mock()
    system.memory.get_recent_memories = Mock(return_value=[])
    
    components = init_autonomous_components(system)
    
    action_types = set()
    for _ in range(20):
        result = run_autonomous_tick(system, components)
        if 'action' in result:
            action_types.add(result['action'].action_type)
        
    # Should have variety
    assert len(action_types) >= 2


def test_full_integration_syncs_state():
    """Test full integration syncs state bidirectionally."""
    os.environ['ONT_AUTONOMOUS_MODE_ENABLE'] = '1'
    
    system = Mock()
    system.internal_state = {
        'creative_drive': 0.7,
        'arousal': 0.6,
        'curiosity': 0.8,
        'trust': 0.5,
        'valence': 0.6
    }
    system.memory = Mock()
    system.memory.get_recent_memories = Mock(return_value=[])
    
    components = init_autonomous_components(system)
    result = run_autonomous_tick(system, components)
    
    # State should be synced
    assert 'metacognitive_state' in result
    assert 'self_description' in result
    assert 'thinking_description' in result


def test_full_integration_executes_steps():
    """Test full integration executes action steps."""
    os.environ['ONT_AUTONOMOUS_MODE_ENABLE'] = '1'
    
    system = Mock()
    system.internal_state = {'creative_drive': 0.5, 'arousal': 0.5, 'curiosity': 0.5}
    system.memory = Mock()
    system.memory.get_recent_memories = Mock(return_value=[])
    
    components = init_autonomous_components(system)
    
    # Force goal formation
    components['needs'].needs['expression'] = 0.1  # high need
    
    # Run multiple ticks to form goal and execute steps
    for _ in range(10):
        result = run_autonomous_tick(system, components)
        if result.get('step_executed'):
            # Step was executed
            assert 'step_id' in result['step_executed']
            assert 'success' in result['step_executed']
            break


def test_emotional_history_tracked():
    """Test emotional history is tracked for correlation."""
    os.environ['ONT_AUTONOMOUS_MODE_ENABLE'] = '1'
    
    system = Mock()
    system.internal_state = {
        'arousal': 0.7,
        'valence': 0.8,
        'creative_drive': 0.5,
        'curiosity': 0.5
    }
    system.memory = Mock()
    system.memory.get_recent_memories = Mock(return_value=[])
    
    components = init_autonomous_components(system)
    
    # Run multiple ticks
    for _ in range(5):
        run_autonomous_tick(system, components)
        
    # Emotional history should be populated
    assert len(components['emotional_history']) == 5
    assert 'arousal' in components['emotional_history'][0]
    assert 'valence' in components['emotional_history'][0]
    assert 'emotion' in components['emotional_history'][0]
