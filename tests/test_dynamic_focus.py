"""
Тесты для проверки динамического переключения focus.
"""
import pytest


def test_focus_switches_to_caretaker():
    """Проверяет, что focus переключается на caretaker при обращении воспитателя"""
    from src.core.core import OntogenSystem
    
    system = OntogenSystem()
    system.internal_state["focus"] = "self"
    
    observation = "Воспитатель говорит: Привет!"
    system._update_internal_state(observation, "", {})
    
    assert system.internal_state["focus"] == "caretaker"


def test_focus_switches_to_environment():
    """Проверяет, что focus переключается на environment при исследовании"""
    from src.core.core import OntogenSystem
    
    system = OntogenSystem()
    system.internal_state["focus"] = "self"
    system.internal_state["curiosity"] = 0.7  # Высокое любопытство
    
    observation = "Вижу интересный предмет на столе"
    system._update_internal_state(observation, "", {})
    
    assert system.internal_state["focus"] == "environment"


def test_focus_switches_to_self():
    """Проверяет, что focus переключается на self при рефлексии"""
    from src.core.core import OntogenSystem
    
    system = OntogenSystem()
    system.internal_state["focus"] = "caretaker"
    system.internal_state["arousal"] = 0.2  # Низкое возбуждение
    
    observation = "Думаю о смысле существования"
    system._update_internal_state(observation, "", {})
    
    assert system.internal_state["focus"] == "self"


def test_focus_maintains_on_low_arousal():
    """Проверяет, что focus переключается на self при низком возбуждении"""
    from src.core.core import OntogenSystem
    
    system = OntogenSystem()
    system.internal_state["focus"] = "environment"
    system.internal_state["arousal"] = 0.1  # Очень низкое возбуждение
    
    observation = "Тихо и спокойно"
    system._update_internal_state(observation, "", {})
    
    assert system.internal_state["focus"] == "self"


def test_focus_default_initialization():
    """Проверяет, что focus инициализируется по умолчанию"""
    from src.core.core import OntogenSystem
    
    system = OntogenSystem()
    
    # Удаляем focus чтобы проверить инициализацию
    if "focus" in system.internal_state:
        del system.internal_state["focus"]
    
    observation = "Обычная ситуация"
    system._update_internal_state(observation, "", {})
    
    assert "focus" in system.internal_state
    assert system.internal_state["focus"] in ["caretaker", "self", "environment"]
