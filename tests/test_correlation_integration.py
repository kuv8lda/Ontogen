"""Integration test: CorrelationMonitor in OntogenSystem."""
import os
import pytest


def test_correlation_monitor_integration_enabled(monkeypatch):
    """Test CorrelationMonitor is initialized when enabled."""
    monkeypatch.setenv('ONT_CORRELATION_MONITOR_ENABLE', '1')
    monkeypatch.setenv('ONT_MEMORY_STORE', '0')
    
    from src.core.core import OntogenSystem
    system = OntogenSystem()
    
    assert hasattr(system, '_correlation_monitor')
    assert system._correlation_monitor is not None
    assert system._correlation_monitor.window_size > 0


def test_correlation_monitor_integration_disabled(monkeypatch):
    """Test CorrelationMonitor is None when disabled."""
    monkeypatch.setenv('ONT_CORRELATION_MONITOR_ENABLE', '0')
    monkeypatch.setenv('ONT_MEMORY_STORE', '0')
    
    from src.core.core import OntogenSystem
    system = OntogenSystem()
    
    assert system._correlation_monitor is None


def test_correlation_monitor_receives_updates(monkeypatch):
    """Test monitor receives updates during state changes."""
    monkeypatch.setenv('ONT_CORRELATION_MONITOR_ENABLE', '1')
    monkeypatch.setenv('ONT_MEMORY_STORE', '0')
    
    from src.core.core import OntogenSystem
    system = OntogenSystem()
    
    # Simulate state updates
    for i in range(12):
        system._last_novelty = 0.5 + i * 0.02
        system.internal_state['curiosity'] = 0.6 + i * 0.02
        system._update_internal_state("test", "response", {})
    
    stats = system._correlation_monitor.get_stats()
    assert stats['samples']['novelty'] >= 10
    assert stats['samples']['curiosity'] >= 10
