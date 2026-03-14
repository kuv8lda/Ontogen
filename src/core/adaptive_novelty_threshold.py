"""Adaptive novelty threshold based on emotional state.

T-NATURAL-002: Динамический порог новизны вместо константы.

Философия:
- Человек запоминает даже малозначимые детали в эмоционально насыщенных ситуациях
- При высоком arousal/valence порог снижается (запоминаем больше)
- При низком trust порог повышается (фильтруем подозрительное)
"""


def calculate_adaptive_threshold(base_threshold: float, emotional_state: dict) -> float:
    """Вычисляет адаптивный порог новизны на основе эмоционального состояния.
    
    Args:
        base_threshold: Базовый порог (из config.MEMORY_STORE_MIN_NOVELTY)
        emotional_state: Словарь с arousal, valence, trust
        
    Returns:
        Адаптивный порог новизны
        
    Примеры:
        >>> calculate_adaptive_threshold(0.02, {"arousal": 0.8, "valence": 0.7, "trust": 0.5})
        ~0.01  # Снижен из-за высокого arousal/valence
        
        >>> calculate_adaptive_threshold(0.02, {"arousal": 0.2, "valence": 0.3, "trust": 0.3})
        ~0.03  # Повышен из-за низкого trust
    """
    arousal = float(emotional_state.get('arousal', 0.3))
    valence = float(emotional_state.get('valence', 0.5))
    trust = float(emotional_state.get('trust', 0.5))
    
    # Высокое возбуждение → ниже порог (запоминаем больше)
    arousal_factor = 1.0 - (arousal * 0.6)
    
    # Позитивная валентность → ниже порог
    valence_factor = 1.0 - ((valence - 0.5) * 0.2)
    
    # Низкое доверие → выше порог (фильтруем)
    trust_factor = 1.5 - (trust * 0.5)
    
    # Комбинируем факторы
    combined_factor = arousal_factor * valence_factor * trust_factor
    
    # Ограничиваем диапазон [0.3, 2.0] от базового
    combined_factor = max(0.3, min(2.0, combined_factor))
    
    return base_threshold * combined_factor


def should_store_memory(novelty: float, emotional_state: dict, base_threshold: float = 0.02) -> bool:
    """Решение о сохранении воспоминания с учётом эмоционального состояния.
    
    Args:
        novelty: Вычисленная новизна
        emotional_state: Словарь с arousal, valence, trust
        base_threshold: Базовый порог (default 0.02)
        
    Returns:
        True если воспоминание должно быть сохранено
    """
    adaptive_threshold = calculate_adaptive_threshold(base_threshold, emotional_state)
    return novelty >= adaptive_threshold
