"""Tests for SelfModel (T-AUTONOMOUS-003)"""
import pytest
import time
from src.core.self_model import SelfModel


def test_initialization():
    """Self-model starts with no traits or values."""
    model = SelfModel()
    assert len(model.traits) == 0
    assert len(model.values) == 0
    assert model.self_perception == 0.0


def test_emotion_interpretation_excited():
    """High arousal + high valence = excited."""
    model = SelfModel()
    emotion = model.interpret_emotion(arousal=0.8, valence=0.8)
    assert emotion == 'восторженный'


def test_emotion_interpretation_anxious():
    """High arousal + low valence = anxious."""
    model = SelfModel()
    emotion = model.interpret_emotion(arousal=0.8, valence=0.2)
    assert emotion == 'тревожный'


def test_emotion_interpretation_calm():
    """Low arousal + high valence = calm."""
    model = SelfModel()
    emotion = model.interpret_emotion(arousal=0.2, valence=0.8)
    assert emotion == 'спокойный'


def test_emotion_interpretation_melancholic():
    """Low arousal + low valence = melancholic."""
    model = SelfModel()
    emotion = model.interpret_emotion(arousal=0.2, valence=0.2)
    assert emotion == 'меланхоличный'


def test_emotion_interpretation_neutral():
    """Medium arousal + medium valence = neutral."""
    model = SelfModel()
    emotion = model.interpret_emotion(arousal=0.5, valence=0.5)
    assert emotion == 'нейтральный'


def test_emotional_history():
    """Emotional history is recorded."""
    model = SelfModel()
    model.interpret_emotion(0.8, 0.8)
    model.interpret_emotion(0.2, 0.2)
    
    assert len(model.emotional_history) == 2


def test_behavior_recording():
    """Behaviors are recorded for trait emergence."""
    model = SelfModel()
    model.record_behavior('creative')
    model.record_behavior('social')
    
    assert len(model.behavior_history) == 2


def test_trait_emergence():
    """Traits emerge from repeated behaviors."""
    model = SelfModel(trait_window_seconds=10.0)
    
    # Record creative behaviors
    for _ in range(7):
        model.record_behavior('creative')
    for _ in range(3):
        model.record_behavior('social')
    
    model.update_traits()
    
    assert 'творческий' in model.traits
    assert model.traits['творческий'] == 0.7


def test_trait_time_window():
    """Only recent behaviors contribute to traits."""
    model = SelfModel(trait_window_seconds=0.5)
    
    model.record_behavior('creative')
    time.sleep(0.6)
    model.record_behavior('social')
    
    model.update_traits()
    
    # Only 'social' should be in window
    assert 'общительный' in model.traits
    assert 'творческий' not in model.traits


def test_value_formation():
    """Values form from satisfaction patterns."""
    model = SelfModel()
    
    satisfaction = [
        {'need': 'expression'},
        {'need': 'expression'},
        {'need': 'connection'}
    ]
    
    model.form_values(satisfaction)
    
    assert 'творчество' in model.values
    assert model.values['творчество'] > model.values['связь']


def test_self_perception_growth():
    """Self-perception grows with observations."""
    model = SelfModel()
    
    model.update_self_perception(0)
    p0 = model.self_perception
    
    model.update_self_perception(10)
    p10 = model.self_perception
    
    model.update_self_perception(100)
    p100 = model.self_perception
    
    assert p0 < p10 < p100
    assert p100 <= 1.0


def test_self_description_empty():
    """Self-description when no traits/values."""
    model = SelfModel()
    desc = model.describe_self()
    assert 'не знаю' in desc.lower()


def test_self_description_with_traits():
    """Self-description includes traits."""
    model = SelfModel()
    
    for _ in range(5):
        model.record_behavior('creative')
    model.update_traits()
    
    desc = model.describe_self()
    assert 'творческий' in desc


def test_dominant_trait():
    """Can identify dominant trait."""
    model = SelfModel()
    
    for _ in range(7):
        model.record_behavior('creative')
    for _ in range(3):
        model.record_behavior('social')
    model.update_traits()
    
    assert model.get_dominant_trait() == 'творческий'


def test_dominant_value():
    """Can identify dominant value."""
    model = SelfModel()
    
    satisfaction = [
        {'need': 'expression'},
        {'need': 'expression'},
        {'need': 'connection'}
    ]
    model.form_values(satisfaction)
    
    assert model.get_dominant_value() == 'творчество'


def test_emergent_not_predefined():
    """Traits emerge from behavior, not predefined."""
    model = SelfModel()
    
    # No traits initially
    assert len(model.traits) == 0
    
    # Traits appear only after behaviors
    model.record_behavior('creative')
    model.update_traits()
    
    assert len(model.traits) > 0
