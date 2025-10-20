"""Tests for LoggingNoiseGuard (T-P1-020)"""
import time
from src.core.logging_noise_guard import LoggingNoiseGuard

def test_within_budget():
    """Events within budget are allowed"""
    guard = LoggingNoiseGuard(window_sec=1.0, max_events_per_window=5)
    for i in range(5):
        assert guard.check('test.category') is True

def test_exceeds_budget():
    """Events exceeding budget are blocked"""
    guard = LoggingNoiseGuard(window_sec=1.0, max_events_per_window=3)
    
    # First 3 allowed
    for i in range(3):
        assert guard.check('test.category') is True
    
    # 4th blocked
    assert guard.check('test.category') is False
    
    # Violation counter incremented
    assert guard._violations['test.category'] > 0

def test_window_expiry():
    """Old events expire after window"""
    guard = LoggingNoiseGuard(window_sec=0.1, max_events_per_window=2)
    
    # Fill budget
    assert guard.check('test.category') is True
    assert guard.check('test.category') is True
    assert guard.check('test.category') is False  # Blocked
    
    # Wait for window to expire
    time.sleep(0.15)
    
    # Budget restored
    assert guard.check('test.category') is True

def test_multiple_categories():
    """Different categories have independent budgets"""
    guard = LoggingNoiseGuard(window_sec=1.0, max_events_per_window=2)
    
    # Category A
    assert guard.check('cat.a') is True
    assert guard.check('cat.a') is True
    assert guard.check('cat.a') is False  # Blocked
    
    # Category B (independent)
    assert guard.check('cat.b') is True
    assert guard.check('cat.b') is True
    assert guard.check('cat.b') is False  # Blocked

def test_report_generation():
    """Report generates summary stats"""
    guard = LoggingNoiseGuard(window_sec=1.0, max_events_per_window=5)
    
    guard.check('cat.a')
    guard.check('cat.a')
    guard.check('cat.b')
    
    report = guard.report(force=True)
    
    assert report is not None
    assert 'cat.a' in report
    assert report['cat.a']['count'] == 2
    assert report['cat.a']['limit'] == 5
    assert report['cat.b']['count'] == 1

def test_report_interval():
    """Report respects interval (not forced)"""
    guard = LoggingNoiseGuard(window_sec=1.0, max_events_per_window=5)
    guard.check('test')
    
    # First report (force to establish baseline)
    report1 = guard.report(force=True)
    assert report1 is not None
    
    # Immediate second call (within interval)
    report2 = guard.report(force=False, report_interval_sec=1.0)
    assert report2 is None  # Suppressed
    
    # Wait for interval to pass
    time.sleep(1.1)
    report3 = guard.report(force=False, report_interval_sec=1.0)
    assert report3 is not None  # Allowed after interval

def test_utilization_calculation():
    """Utilization is correctly calculated"""
    guard = LoggingNoiseGuard(window_sec=1.0, max_events_per_window=10)
    
    for i in range(5):
        guard.check('test')
    
    report = guard.report(force=True)
    assert report['test']['utilization'] == 0.5  # 5/10

def test_reset():
    """Reset clears all state"""
    guard = LoggingNoiseGuard(window_sec=1.0, max_events_per_window=2)
    
    guard.check('test')
    guard.check('test')
    guard.check('test')  # Violation
    
    guard.reset()
    
    # Budget restored
    assert guard.check('test') is True
    assert len(guard._violations) == 0
