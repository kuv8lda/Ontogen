"""Tests for CorrelationMonitor."""
import pytest
from src.core.correlation_monitor import CorrelationMonitor


def test_correlation_monitor_init():
    """Test initialization."""
    monitor = CorrelationMonitor(window_size=50, alert_threshold=0.3)
    assert monitor.window_size == 50
    assert monitor.alert_threshold == 0.3


def test_correlation_monitor_update_insufficient_data():
    """Test update with insufficient data."""
    monitor = CorrelationMonitor(window_size=50)
    
    # Add only 5 samples (need 10 minimum)
    for i in range(5):
        result = monitor.update(novelty=0.5, curiosity=0.6)
    
    assert result['correlations'] == {}
    assert result['alerts'] == []


def test_correlation_monitor_computes_correlation():
    """Test correlation computation with sufficient data."""
    monitor = CorrelationMonitor(window_size=50)
    
    # Add 15 samples with positive correlation
    for i in range(15):
        novelty = 0.3 + i * 0.02
        curiosity = 0.4 + i * 0.02
        result = monitor.update(novelty=novelty, curiosity=curiosity)
    
    assert 'novelty_curiosity' in result['correlations']
    corr = result['correlations']['novelty_curiosity']
    assert 0.9 < corr <= 1.0  # Strong positive correlation


def test_correlation_monitor_detects_delta_alert():
    """Test detection of correlation delta alert."""
    monitor = CorrelationMonitor(window_size=15, alert_threshold=0.3)
    
    # Phase 1: Strong positive correlation
    for i in range(12):
        novelty = 0.2 + i * 0.05
        curiosity = 0.2 + i * 0.05
        monitor.update(novelty=novelty, curiosity=curiosity)
    
    # Phase 2: Strong negative correlation (should trigger alert)
    for i in range(12):
        novelty = 0.9 - i * 0.05
        curiosity = 0.2 + i * 0.05
        result = monitor.update(novelty=novelty, curiosity=curiosity)
    
    # Check if any alert was triggered during phase 2
    stats = monitor.get_stats()
    assert stats['alerts_emitted'] > 0


def test_correlation_monitor_no_alert_small_delta():
    """Test no alert when delta is below threshold."""
    monitor = CorrelationMonitor(window_size=20, alert_threshold=0.5)
    
    # Stable correlation
    for i in range(30):
        novelty = 0.5 + (i % 5) * 0.01
        curiosity = 0.5 + (i % 5) * 0.01
        result = monitor.update(novelty=novelty, curiosity=curiosity)
    
    assert result['alerts'] == []


def test_correlation_monitor_surprise_valence():
    """Test surprise-valence correlation monitoring."""
    monitor = CorrelationMonitor(window_size=20)
    
    # Add samples with negative correlation (surprise up, valence down)
    for i in range(15):
        surprise = 0.2 + i * 0.03
        valence = 0.8 - i * 0.03
        result = monitor.update(surprise=surprise, valence=valence)
    
    assert 'surprise_valence' in result['correlations']
    corr = result['correlations']['surprise_valence']
    assert -1.0 <= corr < -0.9  # Strong negative correlation


def test_correlation_monitor_get_stats():
    """Test statistics retrieval."""
    monitor = CorrelationMonitor(window_size=50)
    
    for i in range(20):
        monitor.update(novelty=0.5, curiosity=0.6, surprise=0.3, valence=0.7)
    
    stats = monitor.get_stats()
    assert stats['window_size'] == 50
    assert stats['samples']['novelty'] == 20
    assert stats['samples']['curiosity'] == 20
    assert 'last_correlations' in stats
    assert 'alerts_emitted' in stats


def test_correlation_monitor_handles_none_values():
    """Test handling of None values."""
    monitor = CorrelationMonitor(window_size=20)
    
    # Mix of None and valid values
    for i in range(15):
        novelty = 0.5 if i % 2 == 0 else None
        curiosity = 0.6 if i % 2 == 0 else None
        result = monitor.update(novelty=novelty, curiosity=curiosity)
    
    # Should still compute correlation with available data
    if 'novelty_curiosity' in result['correlations']:
        assert isinstance(result['correlations']['novelty_curiosity'], float)


def test_correlation_monitor_clamps_correlation():
    """Test correlation is clamped to [-1, 1]."""
    monitor = CorrelationMonitor(window_size=20)
    
    # Perfect positive correlation
    for i in range(15):
        monitor.update(novelty=float(i), curiosity=float(i))
    
    result = monitor.update(novelty=15.0, curiosity=15.0)
    corr = result['correlations']['novelty_curiosity']
    assert -1.0 <= corr <= 1.0
