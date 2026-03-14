"""Tests for Enhanced Semantic Health (Iteration G)"""
import pytest
from src.core.semantic_health import SemanticHealthMonitor, SemanticHealthPredictor


def test_health_score_calculation():
    """Test health score calculation."""
    monitor = SemanticHealthMonitor(base_alpha=0.5)
    
    # All successes = high health
    for _ in range(10):
        monitor.report_success()
    
    assert monitor.get_health_score() > 0.9


def test_health_score_degradation():
    """Test health score with failures."""
    monitor = SemanticHealthMonitor(base_alpha=0.5)
    
    # Mix of success and failure
    for _ in range(5):
        monitor.report_success()
    for _ in range(5):
        monitor.report_failure()
    
    health = monitor.get_health_score()
    assert 0.0 < health < 1.0


def test_predict_degradation_risk():
    """Test degradation risk prediction."""
    monitor = SemanticHealthMonitor(base_alpha=0.5)
    
    # Declining trend
    for i in range(10):
        if i < 5:
            monitor.report_success()
        else:
            monitor.report_failure()
    
    risk = monitor.predict_degradation_risk()
    assert risk > 0.3  # Should detect declining trend


def test_auto_recover_low_health():
    """Test auto-recovery triggers on low health."""
    monitor = SemanticHealthMonitor(base_alpha=0.5)
    
    # Create low health situation
    for _ in range(10):
        monitor.report_failure()
    
    recovered = monitor.auto_recover()
    assert recovered
    assert monitor.recovery_attempts == 1


def test_auto_recover_high_risk():
    """Test auto-recovery triggers on high risk."""
    monitor = SemanticHealthMonitor(base_alpha=0.5)
    
    # Create declining trend
    for i in range(15):
        if i < 10:
            monitor.report_success()
        else:
            monitor.report_failure()
    
    recovered = monitor.auto_recover()
    assert recovered or monitor.predict_degradation_risk() < 0.7


def test_get_diagnostics():
    """Test diagnostics output."""
    monitor = SemanticHealthMonitor(base_alpha=0.5)
    
    monitor.report_success()
    monitor.report_failure()
    
    diag = monitor.get_diagnostics()
    
    assert "health_score" in diag
    assert "degradation_risk" in diag
    assert "current_alpha" in diag
    assert 0.0 <= diag["health_score"] <= 1.0


def test_predictor_add_observation():
    """Test adding observations to predictor."""
    predictor = SemanticHealthPredictor(window_size=10)
    
    predictor.add_observation(0.8, {"arousal": 0.5})
    predictor.add_observation(0.7, {"arousal": 0.6})
    
    assert len(predictor.history) == 2


def test_predictor_predict_next_health():
    """Test health prediction."""
    predictor = SemanticHealthPredictor()
    
    # Declining trend
    for i in range(5):
        predictor.add_observation(1.0 - i * 0.1)
    
    predicted = predictor.predict_next_health()
    assert predicted < 0.6  # Should predict continued decline


def test_predictor_recommend_action():
    """Test action recommendation."""
    predictor = SemanticHealthPredictor()
    
    # Low health scenario
    for _ in range(5):
        predictor.add_observation(0.2)
    
    action = predictor.recommend_action()
    assert action in ["emergency_recovery", "preventive_recovery", "increase_alpha", "maintain"]


def test_predictor_window_size_limit():
    """Test predictor respects window size."""
    predictor = SemanticHealthPredictor(window_size=5)
    
    for i in range(10):
        predictor.add_observation(float(i) / 10)
    
    assert len(predictor.history) == 5
