"""Tests for Adaptive Semantic Health Response (T-P4-045)."""
import pytest
from src.core.semantic_health import SemanticHealthMonitor


class TestSemanticHealthAlphaAdjustment:
    """Test alpha adjustment based on semantic health."""
    
    def test_alpha_decreases_on_failures(self):
        """Alpha понижается при сбоях semantic пути."""
        monitor = SemanticHealthMonitor(base_alpha=0.6)
        
        # Регистрируем 3 сбоя подряд
        for _ in range(3):
            monitor.report_failure()
        
        # Alpha должен понизиться
        assert monitor.get_alpha() < 0.6
        assert monitor.get_alpha() >= 0.0
    
    def test_alpha_stable_on_single_failure(self):
        """Alpha стабилен при единичном сбое."""
        monitor = SemanticHealthMonitor(base_alpha=0.6)
        
        monitor.report_failure()
        
        # Alpha не должен измениться после одного сбоя
        assert monitor.get_alpha() == 0.6


class TestAlphaRecovery:
    """Test alpha recovery after degradation."""
    
    def test_alpha_recovers_after_successes(self):
        """Alpha восстанавливается после серии успехов."""
        monitor = SemanticHealthMonitor(base_alpha=0.6)
        
        # Сначала деградация
        for _ in range(3):
            monitor.report_failure()
        
        degraded_alpha = monitor.get_alpha()
        assert degraded_alpha < 0.6
        
        # Затем восстановление
        for _ in range(10):
            monitor.report_success()
        
        # Alpha должен приблизиться к базовому
        recovered_alpha = monitor.get_alpha()
        assert recovered_alpha > degraded_alpha
        assert recovered_alpha <= 0.6
    
    def test_alpha_gradual_recovery(self):
        """Alpha восстанавливается постепенно."""
        monitor = SemanticHealthMonitor(base_alpha=0.6)
        
        # Деградация
        for _ in range(3):
            monitor.report_failure()
        
        # Постепенное восстановление
        alphas = []
        for _ in range(20):
            monitor.report_success()
            alphas.append(monitor.get_alpha())
        
        # Должна быть монотонная тенденция к росту
        assert alphas[-1] > alphas[0]
        # Но не мгновенное восстановление
        assert alphas[4] < 0.6
