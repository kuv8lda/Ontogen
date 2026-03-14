"""Soft emotional bounds - natural emotion modeling without hard clamps.

T-NATURAL-001: Устранение жёсткого клампирования эмоций [0,1].

Философия:
- Человеческие эмоции не имеют жёстких границ
- Экстремальные состояния (паника, эйфория) естественны
- Мягкое ограничение через tanh позволяет выход за "нормальные" пределы
- Диапазон: примерно [-0.3, 1.3] с мягкими границами
"""
import math


def soft_bound(value: float, center: float = 0.5, scale: float = 0.8, steepness: float = 0.5, min_asymptote: float = 0.15) -> float:
    """Мягкое ограничение эмоционального значения через tanh.
    
    T-MEMORY-004: Arousal floor fix - поднят min_asymptote с 0.001 до 0.15
    
    Args:
        value: Исходное значение
        center: Центр диапазона (default 0.5)
        scale: Масштаб диапазона (default 0.8 для расширенного диапазона)
        steepness: Крутизна сигмоиды (default 0.5 для мягкого перехода)
        min_asymptote: Минимальная асимптота (default 0.15 для arousal)
    
    Returns:
        Мягко ограниченное значение
        
    Примеры:
        >>> soft_bound(0.5)  # центр
        0.5
        >>> soft_bound(2.0)  # экстремум
        ~1.2
        >>> soft_bound(-1.0)  # экстремум
        ~-0.2
    """
    # Минимальная асимптота
    if min_asymptote is not None and value < min_asymptote:
        return min_asymptote
    
    # Если значение в нормальных пределах [0, 1], не изменяем
    if 0.0 <= value <= 1.0:
        return value
    
    # Применяем tanh только для экстремальных значений
    if value > 1.0:
        # Мягкое ограничение сверху
        excess = value - 1.0
        return 1.0 + 0.3 * math.tanh(excess / 0.3)  # асимптота к 1.3
    else:
        # Мягкое ограничение снизу
        deficit = value
        return -0.3 * math.tanh(-deficit / 0.3)  # асимптота к -0.3


def apply_soft_bounds(state: dict) -> dict:
    """Применяет мягкие границы ко всем эмоциональным состояниям.
    
    Args:
        state: Словарь внутреннего состояния
        
    Returns:
        Обновлённый словарь с мягко ограниченными значениями
    """
    emotional_keys = ["trust", "arousal", "valence", "curiosity", "mood", "dopamine_spike"]
    
    for key in emotional_keys:
        if key in state and isinstance(state[key], (int, float)):
            state[key] = soft_bound(float(state[key]))
    
    return state


def is_extreme_state(value: float, threshold: float = 1.0) -> bool:
    """Проверяет, является ли состояние экстремальным.
    
    Args:
        value: Значение состояния
        threshold: Порог экстремальности (default 1.0)
        
    Returns:
        True если значение выходит за нормальные пределы [0, 1]
    """
    return value < 0.0 or value > threshold
