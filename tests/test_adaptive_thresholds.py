"""Tests for Adaptive Novelty Thresholds (T-P4-044)."""
import pytest
from src.core.adaptive_thresholds import AdaptiveThresholdManager


class TestAdaptiveThresholdAdjustment:
    """Test adaptive threshold adjustment based on rolling density."""
    
    def test_threshold_increases_on_high_density(self):
        """Порог повышается при высокой плотности низконовизных записей."""
        manager = AdaptiveThresholdManager(window_size=20, base_threshold=0.1)
        
        # Заполняем окно низконовизными значениями (density > 0.7)
        for _ in range(20):
            manager.update(0.05)  # Ниже base_threshold
        
        # Порог должен повыситься
        assert manager.get_threshold() > 0.1
        assert manager.get_threshold() <= 0.5  # Не выше максимума
    
    def test_threshold_decreases_on_low_density(self):
        """Порог понижается при низкой плотности низконовизных записей."""
        manager = AdaptiveThresholdManager(window_size=20, base_threshold=0.1)
        
        # Заполняем окно высоконовизными значениями (density < 0.3)
        for _ in range(20):
            manager.update(0.5)  # Выше base_threshold
        
        # Порог должен понизиться
        assert manager.get_threshold() < 0.1
        assert manager.get_threshold() >= 0.01  # Не ниже минимума


class TestThresholdStability:
    """Test threshold stability and convergence."""
    
    def test_threshold_converges_to_base(self):
        """Порог плавно возвращается к базовому при средней density."""
        manager = AdaptiveThresholdManager(window_size=20, base_threshold=0.1)
        
        # Сначала повышаем порог
        for _ in range(20):
            manager.update(0.05)
        
        initial_threshold = manager.get_threshold()
        assert initial_threshold > 0.1
        
        # Затем подаём средние значения (density ~0.5)
        for _ in range(50):
            manager.update(0.15)  # Около base_threshold
        
        # Порог должен приблизиться к базовому
        final_threshold = manager.get_threshold()
        assert abs(final_threshold - 0.1) < abs(initial_threshold - 0.1)
    
    def test_threshold_stable_with_mixed_input(self):
        """Порог стабилен при смешанном вводе."""
        manager = AdaptiveThresholdManager(window_size=20, base_threshold=0.1)
        
        # Смешанный ввод
        for i in range(40):
            manager.update(0.05 if i % 2 == 0 else 0.5)
        
        # Порог должен быть близок к базовому
        assert 0.08 <= manager.get_threshold() <= 0.12
