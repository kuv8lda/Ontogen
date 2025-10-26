"""Tests for mixed_stress scenario (T-P3-038)."""
import json
import pytest
from pathlib import Path


def test_mixed_stress_scenario_exists():
    """Scenario file exists and is valid JSON."""
    path = Path('scripts/dynamics_scenarios/mixed_stress.json')
    assert path.exists(), "mixed_stress.json not found"
    
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    assert 'name' in data
    assert data['name'] == 'mixed_stress'
    assert 'steps' in data
    assert isinstance(data['steps'], list)
    assert len(data['steps']) >= 10, "Should have at least 10 steps for stress testing"


def test_mixed_stress_has_sentiment_variety():
    """Scenario contains both positive and negative sentiment."""
    path = Path('scripts/dynamics_scenarios/mixed_stress.json')
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    steps_text = ' '.join(data['steps']).lower()
    
    # Positive keywords
    positive = ['молодец', 'отличн', 'лучш', 'горж', 'великолепн', 'невероятн', 'потрясающ', 'браво']
    has_positive = any(word in steps_text for word in positive)
    
    # Negative keywords
    negative = ['ненавижу', 'ужас', 'провал', 'разочаров', 'отвратительн', 'ярост']
    has_negative = any(word in steps_text for word in negative)
    
    assert has_positive, "Should contain positive sentiment"
    assert has_negative, "Should contain negative sentiment"


def test_mixed_stress_has_novelty_variety():
    """Scenario contains both high and low novelty inputs."""
    path = Path('scripts/dynamics_scenarios/mixed_stress.json')
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # High novelty: long scientific facts
    high_novelty_count = sum(1 for step in data['steps'] if len(step) > 80)
    
    # Low novelty: short simple phrases
    low_novelty_count = sum(1 for step in data['steps'] if len(step) < 20)
    
    assert high_novelty_count >= 3, "Should have at least 3 high-novelty inputs"
    assert low_novelty_count >= 3, "Should have at least 3 low-novelty inputs"


def test_saturation_ratio_calculation():
    """Saturation ratio correctly identifies extreme values."""
    def sat_ratio(series):
        if not series:
            return 0.0
        extreme_count = sum(1 for v in series if v > 0.8 or v < 0.2)
        return extreme_count / len(series)
    
    # All extreme
    assert sat_ratio([0.9, 0.1, 0.95, 0.15]) == 1.0
    
    # Half extreme
    assert sat_ratio([0.9, 0.5, 0.1, 0.6]) == 0.5
    
    # No extreme
    assert sat_ratio([0.5, 0.6, 0.4, 0.7]) == 0.0
    
    # Empty
    assert sat_ratio([]) == 0.0


def test_valence_swings_calculation():
    """Valence swings correctly count large changes."""
    series = [0.8, 0.3, 0.9, 0.2, 0.7]  # 4 swings > 0.3
    swings = sum(1 for i in range(1, len(series)) if abs(series[i] - series[i-1]) > 0.3)
    assert swings == 4
    
    # No swings
    series_stable = [0.5, 0.52, 0.48, 0.51]
    swings_stable = sum(1 for i in range(1, len(series_stable)) if abs(series_stable[i] - series_stable[i-1]) > 0.3)
    assert swings_stable == 0


def test_mixed_stress_description():
    """Scenario has descriptive metadata."""
    path = Path('scripts/dynamics_scenarios/mixed_stress.json')
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    assert 'description' in data
    assert len(data['description']) > 20, "Description should be meaningful"
    assert 'saturation' in data['description'].lower() or 'stress' in data['description'].lower()
