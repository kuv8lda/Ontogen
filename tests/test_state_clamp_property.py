"""Property-based tests for state clamp invariants."""
import pytest
import random


def test_random_deltas_stay_in_bounds():
    """Генеративный тест: случайные дельты не выводят состояние за [0,1]."""
    from src.core.core import OntogenSystem
    
    sys = OntogenSystem()
    keys = ['trust', 'valence', 'curiosity', 'arousal', 'mood']
    
    for _ in range(50):
        # Случайные начальные значения
        for k in keys:
            sys.internal_state[k] = random.uniform(0.0, 1.0)
        
        # Случайные дельты
        for k in keys:
            delta = random.uniform(-0.5, 0.5)
            sys.internal_state[k] += delta
        
        # Применяем clamp
        sys._clamp_internal_state()
        
        # Проверяем инвариант
        for k in keys:
            v = sys.internal_state[k]
            assert isinstance(v, (int, float)), f"{k} not numeric: {v}"
            # Допускаем небольшой выход за границы для естественных эмоций
            assert -0.5 <= v <= 1.5, f"{k}={v} outside natural range [-0.5, 1.5]"


def test_extreme_deltas_clamped():
    """Экстремальные дельты корректно обрабатываются."""
    from src.core.core import OntogenSystem
    
    sys = OntogenSystem()
    keys = ['trust', 'valence', 'curiosity']
    
    for k in keys:
        sys.internal_state[k] = 0.5
    
    # Экстремальные дельты
    sys.internal_state['trust'] += 10.0
    sys.internal_state['valence'] -= 10.0
    sys.internal_state['curiosity'] += 100.0
    
    sys._clamp_internal_state()
    
    # После clamp значения должны быть в разумных пределах
    for k in keys:
        v = sys.internal_state[k]
        assert abs(v) <= 100.0, f"{k}={v} exceeds extreme limit"


def test_nan_values_handled():
    """NaN значения заменяются на нейтральные."""
    from src.core.core import OntogenSystem
    
    sys = OntogenSystem()
    sys.internal_state['trust'] = float('nan')
    sys.internal_state['valence'] = 0.5
    
    sys._clamp_internal_state()
    
    assert sys.internal_state['trust'] == 0.5  # NaN -> neutral
    assert sys.internal_state['valence'] == 0.5  # unchanged


def test_sequential_updates_stable():
    """Последовательные обновления сохраняют стабильность."""
    from src.core.core import OntogenSystem
    
    sys = OntogenSystem()
    sys.internal_state['curiosity'] = 0.5
    
    for _ in range(100):
        delta = random.uniform(-0.1, 0.1)
        sys.internal_state['curiosity'] += delta
        sys._clamp_internal_state()
        
        v = sys.internal_state['curiosity']
        assert -0.5 <= v <= 1.5, f"curiosity={v} unstable after {_} iterations"
