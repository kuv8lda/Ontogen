"""Tests for T-NATURAL-002: Adaptive Novelty Threshold."""
import pytest
from src.core.adaptive_novelty_threshold import calculate_adaptive_threshold, should_store_memory


def test_baseline_neutral_state():
    """Нейтральное состояние даёт порог близкий к базовому."""
    base = 0.02
    state = {"arousal": 0.3, "valence": 0.5, "trust": 0.5}
    result = calculate_adaptive_threshold(base, state)
    assert 0.015 < result < 0.025


def test_high_arousal_lowers_threshold():
    """Высокое возбуждение снижает порог."""
    base = 0.02
    state_low = {"arousal": 0.2, "valence": 0.5, "trust": 0.5}
    state_high = {"arousal": 0.9, "valence": 0.5, "trust": 0.5}
    
    threshold_low = calculate_adaptive_threshold(base, state_low)
    threshold_high = calculate_adaptive_threshold(base, state_high)
    
    assert threshold_high < threshold_low


def test_positive_valence_lowers_threshold():
    """Позитивная валентность снижает порог."""
    base = 0.02
    state_negative = {"arousal": 0.5, "valence": 0.2, "trust": 0.5}
    state_positive = {"arousal": 0.5, "valence": 0.9, "trust": 0.5}
    
    threshold_negative = calculate_adaptive_threshold(base, state_negative)
    threshold_positive = calculate_adaptive_threshold(base, state_positive)
    
    assert threshold_positive < threshold_negative


def test_low_trust_raises_threshold():
    """Низкое доверие повышает порог."""
    base = 0.02
    state_low_trust = {"arousal": 0.5, "valence": 0.5, "trust": 0.2}
    state_high_trust = {"arousal": 0.5, "valence": 0.5, "trust": 0.9}
    
    threshold_low = calculate_adaptive_threshold(base, state_low_trust)
    threshold_high = calculate_adaptive_threshold(base, state_high_trust)
    
    assert threshold_low > threshold_high


def test_extreme_emotional_state():
    """Экстремальное эмоциональное состояние сильно снижает порог."""
    base = 0.02
    state = {"arousal": 1.0, "valence": 1.0, "trust": 0.8}
    result = calculate_adaptive_threshold(base, state)
    assert result < base * 0.5


def test_suspicious_state():
    """Подозрительное состояние (низкий trust) повышает порог."""
    base = 0.02
    state = {"arousal": 0.3, "valence": 0.3, "trust": 0.1}
    result = calculate_adaptive_threshold(base, state)
    assert result > base * 1.2


def test_should_store_memory_high_novelty():
    """Высокая новизна всегда сохраняется."""
    state = {"arousal": 0.3, "valence": 0.5, "trust": 0.5}
    assert should_store_memory(0.5, state, base_threshold=0.02) is True


def test_should_store_memory_low_novelty_high_arousal():
    """Низкая новизна сохраняется при высоком arousal."""
    state = {"arousal": 0.9, "valence": 0.8, "trust": 0.7}
    # Порог снизится, поэтому даже 0.01 пройдёт
    assert should_store_memory(0.01, state, base_threshold=0.02) is True


def test_should_store_memory_low_novelty_low_trust():
    """Низкая новизна НЕ сохраняется при низком trust."""
    state = {"arousal": 0.3, "valence": 0.5, "trust": 0.1}
    # Порог повысится, поэтому 0.015 не пройдёт
    assert should_store_memory(0.015, state, base_threshold=0.02) is False


def test_bounds_protection():
    """Порог ограничен разумными пределами."""
    base = 0.02
    # Экстремально низкие значения
    state_extreme_low = {"arousal": 0.0, "valence": 0.0, "trust": 0.0}
    result_low = calculate_adaptive_threshold(base, state_extreme_low)
    assert result_low <= base * 2.0  # Не более 2x
    
    # Экстремально высокие значения
    state_extreme_high = {"arousal": 1.5, "valence": 1.5, "trust": 1.5}
    result_high = calculate_adaptive_threshold(base, state_extreme_high)
    assert result_high >= base * 0.3  # Не менее 0.3x
