"""Tests for Creative Autonomy Foundation (T-P4-046)."""
import pytest


def test_creative_impulse_trigger(ontogen_system):
    """Творческий импульс срабатывает при curiosity > 0.7 AND creative_drive > 0.6 AND cooldown == 0."""
    sys = ontogen_system
    sys.internal_state['curiosity'] = 0.8
    sys.internal_state['creative_drive'] = 0.7
    sys.internal_state['creative_impulse_cooldown'] = 0
    
    sys._maybe_trigger_creative_impulse()
    
    assert sys.internal_state['creative_impulse_cooldown'] > 0


def test_creative_cooldown(ontogen_system):
    """Cooldown декрементируется каждый шаг."""
    sys = ontogen_system
    sys.internal_state['creative_impulse_cooldown'] = 5
    
    sys._maybe_trigger_creative_impulse()
    assert sys.internal_state['creative_impulse_cooldown'] == 4
    
    sys._maybe_trigger_creative_impulse()
    assert sys.internal_state['creative_impulse_cooldown'] == 3


def test_creative_state_bounds(ontogen_system):
    """creative_drive и creative_impulse_cooldown инициализируются корректно."""
    sys = ontogen_system
    
    assert 'creative_drive' in sys.internal_state
    assert 'creative_impulse_cooldown' in sys.internal_state
    assert 0.0 <= sys.internal_state['creative_drive'] <= 1.0
    assert sys.internal_state['creative_impulse_cooldown'] >= 0
