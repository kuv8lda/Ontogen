"""Tests for NeedsSystem (T-AUTONOMOUS-001)"""
import pytest
import time
from src.core.needs_system import NeedsSystem


def test_initialization():
    """All needs start at full satisfaction."""
    needs = NeedsSystem()
    assert all(v == 1.0 for v in needs.needs.values())
    assert needs.get_discomfort() == 0.0


def test_decay():
    """Needs decay over time."""
    needs = NeedsSystem(decay_rate=0.1)
    needs.update(dt=1.0)
    assert all(v < 1.0 for v in needs.needs.values())
    assert needs.get_discomfort() > 0.0


def test_continuous_discomfort():
    """Discomfort is continuous, not threshold-based."""
    needs = NeedsSystem(decay_rate=0.1)
    
    discomforts = []
    for _ in range(5):
        needs.update(dt=1.0)
        discomforts.append(needs.get_discomfort())
    
    # Discomfort increases smoothly
    assert all(discomforts[i] < discomforts[i+1] for i in range(len(discomforts)-1))


def test_energy_restoration_low_arousal():
    """Energy restores when arousal is low (rest)."""
    needs = NeedsSystem(decay_rate=0.1)
    needs.needs['energy'] = 0.5
    
    # Decay: 0.5 - 0.1*1.0 = 0.4
    # Restore: 0.4 + 0.02*1.0 = 0.42
    # Net: decay > restore, but less decay than without rest
    before = needs.needs['energy']
    needs.update(dt=1.0, context={'arousal': 0.2})
    
    # Compare with no-rest scenario
    needs_no_rest = NeedsSystem(decay_rate=0.1)
    needs_no_rest.needs['energy'] = 0.5
    needs_no_rest.update(dt=1.0, context={'arousal': 0.8})
    
    assert needs.needs['energy'] > needs_no_rest.needs['energy']


def test_coherence_restoration_success():
    """Coherence restores on successful actions."""
    needs = NeedsSystem()
    needs.needs['coherence'] = 0.5
    
    needs.update(dt=0.1, context={'action_success': True})
    assert needs.needs['coherence'] > 0.5


def test_connection_restoration_social():
    """Connection restores during social interaction."""
    needs = NeedsSystem()
    needs.needs['connection'] = 0.5
    
    needs.update(dt=0.1, context={'social_interaction': True})
    assert needs.needs['connection'] > 0.5


def test_expression_restoration_creative():
    """Expression restores during creative acts."""
    needs = NeedsSystem()
    needs.needs['expression'] = 0.5
    
    needs.update(dt=0.1, context={'creative_act': True})
    assert needs.needs['expression'] > 0.5


def test_meaning_restoration_goal():
    """Meaning restores when goals are achieved."""
    needs = NeedsSystem()
    needs.needs['meaning'] = 0.5
    
    needs.update(dt=0.1, context={'goal_achieved': True})
    assert needs.needs['meaning'] > 0.5


def test_dominant_need():
    """Dominant need is the one with lowest satisfaction."""
    needs = NeedsSystem()
    needs.needs['energy'] = 0.2
    needs.needs['expression'] = 0.8
    
    assert needs.get_dominant_need() == 'energy'


def test_manual_restoration():
    """Can manually restore specific needs."""
    needs = NeedsSystem()
    needs.needs['energy'] = 0.3
    
    needs.restore_need('energy', 0.5)
    assert needs.needs['energy'] == 0.8


def test_no_overflow():
    """Needs cannot exceed 1.0."""
    needs = NeedsSystem()
    needs.restore_need('energy', 0.5)
    assert needs.needs['energy'] == 1.0


def test_no_underflow():
    """Needs cannot go below 0.0."""
    needs = NeedsSystem(decay_rate=1.0)
    needs.update(dt=10.0)
    assert all(v >= 0.0 for v in needs.needs.values())


def test_auto_dt_calculation():
    """dt is auto-calculated if not provided."""
    needs = NeedsSystem(decay_rate=0.1)
    time.sleep(0.1)
    needs.update()
    assert needs.get_discomfort() > 0.0


def test_probabilistic_influence():
    """Discomfort influences behavior probabilistically (not deterministically)."""
    needs = NeedsSystem()
    needs.needs['expression'] = 0.3  # Low expression
    
    discomfort = needs.get_discomfort()
    
    # Probability of creative impulse
    p_create = (1 - needs.needs['expression']) * 0.5
    
    # Should be non-zero but not 1.0 (probabilistic)
    assert 0.0 < p_create < 1.0
    assert p_create > discomfort * 0.2  # Influenced by specific need


def test_multiple_needs_interaction():
    """Multiple low needs increase overall discomfort."""
    needs = NeedsSystem()
    needs.needs['energy'] = 0.2
    needs.needs['connection'] = 0.2
    needs.needs['expression'] = 0.2
    needs.needs['coherence'] = 0.2
    needs.needs['meaning'] = 0.2
    
    discomfort = needs.get_discomfort()
    # All needs at 0.2 → avg = 0.2 → discomfort = 1 - 0.2 = 0.8
    assert discomfort == 0.8
