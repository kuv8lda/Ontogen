"""Tests for T-NATURAL-001: Soft Emotional Bounds.

Проверяет устранение жёсткого клампирования эмоций [0,1].
"""
import pytest
from src.core.emotional_bounds import soft_bound, apply_soft_bounds, is_extreme_state


def test_soft_bound_center():
    """Центральное значение остаётся неизменным."""
    assert abs(soft_bound(0.5) - 0.5) < 0.01


def test_soft_bound_allows_extremes():
    """Мягкое ограничение позволяет экстремальные значения."""
    # Высокие значения
    result_high = soft_bound(2.0)
    assert result_high > 1.0, "Должно быть > 1.0"
    assert result_high < 1.5, "Но не слишком высоко"
    
    # Низкие значения
    result_low = soft_bound(-1.0)
    assert result_low < 0.0, "Должно быть < 0.0"
    assert result_low > -0.5, "Но не слишком низко"


def test_soft_bound_smooth_transition():
    """Переход через границы плавный."""
    values = [0.8, 0.9, 1.0, 1.1, 1.2]
    results = [soft_bound(v) for v in values]
    
    # Проверяем монотонность
    for i in range(len(results) - 1):
        assert results[i] < results[i+1], "Должна быть монотонность"
    
    # Проверяем плавность (нет резких скачков)
    for i in range(len(results) - 1):
        diff = results[i+1] - results[i]
        assert diff < 0.3, "Переход должен быть плавным"


def test_apply_soft_bounds_to_state():
    """Применение мягких границ к состоянию."""
    state = {
        "trust": 1.5,  # экстремум
        "arousal": 0.5,  # норма
        "valence": -0.2,  # экстремум
        "curiosity": 0.8,  # норма
        "mood": 2.0,  # экстремум
        "other_key": "not_a_number"  # игнорируется
    }
    
    result = apply_soft_bounds(state)
    
    # Экстремальные значения мягко ограничены
    assert result["trust"] > 1.0, "trust должен быть > 1.0"
    assert result["trust"] < 1.5, "но не 1.5"
    
    assert result["valence"] < 0.0, "valence должен быть < 0.0"
    assert result["valence"] > -0.5, "но не слишком низко"
    
    # Нормальные значения мягко скорректированы
    assert abs(result["arousal"] - 0.5) < 0.1
    # 0.8 близко к границе, поэтому может сдвинуться сильнее
    assert result["curiosity"] > 0.7, "Должно остаться высоким"
    assert result["curiosity"] < 1.2, "Но не слишком"
    
    # Не-числовые значения игнорируются
    assert result["other_key"] == "not_a_number"


def test_is_extreme_state():
    """Определение экстремальных состояний."""
    assert is_extreme_state(1.5) is True
    assert is_extreme_state(-0.2) is True
    assert is_extreme_state(0.5) is False
    assert is_extreme_state(0.9) is False
    assert is_extreme_state(1.0) is False


def test_soft_bound_nan_protection():
    """Защита от NaN не входит в soft_bound (обрабатывается выше)."""
    # soft_bound не должен падать на больших значениях
    result = soft_bound(1000.0)
    assert isinstance(result, float)
    assert not (result != result)  # не NaN


def test_soft_bound_symmetry():
    """Симметричность относительно центра."""
    center = 0.5
    offset = 0.5
    
    high = soft_bound(center + offset)
    low = soft_bound(center - offset)
    
    # Расстояния от центра должны быть примерно равны
    high_dist = high - center
    low_dist = center - low
    
    assert abs(high_dist - low_dist) < 0.1, "Должна быть симметрия"
