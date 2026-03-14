"""Tests for Reality Manager (T-P4-049 Phase 5.2)"""
import pytest
import time
from src.core.reality_manager import RealityManager, ConsistencyValidator, BranchInfo


def test_create_branch():
    """Проверяет создание альтернативной ветки."""
    manager = RealityManager()
    
    branch_id = manager.create_branch("p1", "Alternative response", time.time())
    
    assert branch_id == "p1_alt1"
    assert "p1" in manager.point_branches
    assert len(manager.point_branches["p1"]) == 1
    assert branch_id in manager.branches


def test_branch_limit():
    """Проверяет лимит 3 ветки на точку."""
    manager = RealityManager()
    
    # Создаём 3 ветки
    for i in range(3):
        branch_id = manager.create_branch("p1", f"Response {i}", time.time())
        assert branch_id is not None
    
    # 4-я ветка должна вернуть None
    branch_id = manager.create_branch("p1", "Response 4", time.time())
    assert branch_id is None
    assert len(manager.point_branches["p1"]) == 3


def test_switch_branch():
    """Проверяет переключение между ветками."""
    manager = RealityManager()
    
    branch_id = manager.create_branch("p1", "Alternative", time.time())
    assert manager.current_branch == "main"
    
    success = manager.switch_branch(branch_id)
    assert success is True
    assert manager.current_branch == branch_id


def test_switch_to_nonexistent_branch():
    """Проверяет что переключение на несуществующую ветку не работает."""
    manager = RealityManager()
    
    success = manager.switch_branch("nonexistent")
    assert success is False
    assert manager.current_branch == "main"


def test_should_show_alternatives_trigger():
    """Проверяет триггер показа альтернатив."""
    manager = RealityManager()
    
    # Создаём ветку
    manager.create_branch("p1", "Alternative", time.time())
    
    # Триггер: curiosity > 0.7 AND trust < 0.4
    state_trigger = {"curiosity": 0.8, "trust": 0.3}
    assert manager.should_show_alternatives("p1", state_trigger) is True
    
    # Не триггер: низкий curiosity
    state_no_trigger = {"curiosity": 0.5, "trust": 0.3}
    assert manager.should_show_alternatives("p1", state_no_trigger) is False
    
    # Не триггер: высокий trust
    state_no_trigger2 = {"curiosity": 0.8, "trust": 0.6}
    assert manager.should_show_alternatives("p1", state_no_trigger2) is False


def test_should_show_alternatives_no_branches():
    """Проверяет что без веток альтернативы не показываются."""
    manager = RealityManager()
    
    state = {"curiosity": 0.8, "trust": 0.3}
    assert manager.should_show_alternatives("p1", state) is False


def test_revisit_point():
    """Проверяет информацию при повторном посещении точки."""
    manager = RealityManager()
    
    # Создаём 2 ветки
    manager.create_branch("p1", "Alt 1", time.time())
    manager.create_branch("p1", "Alt 2", time.time())
    
    # С триггером
    state_trigger = {"curiosity": 0.8, "trust": 0.3}
    info = manager.revisit_point("p1", state_trigger)
    
    assert info["current"] == "main"
    assert len(info["alternatives"]) == 2
    assert info["can_switch"] is True
    assert info["num_alternatives"] == 2
    
    # Без триггера
    state_no_trigger = {"curiosity": 0.5, "trust": 0.6}
    info = manager.revisit_point("p1", state_no_trigger)
    
    assert len(info["alternatives"]) == 0  # Не показываем
    assert info["can_switch"] is True  # Но переключиться можно
    assert info["num_alternatives"] == 2


def test_consistency_validator_same_branch():
    """Проверяет что переключение на ту же ветку запрещено."""
    validator = ConsistencyValidator()
    branches = {}
    
    is_valid, reason = validator.validate_branch_switch("main", "main", branches)
    assert is_valid is False
    assert reason == "same_branch"


def test_consistency_validator_not_found():
    """Проверяет что переключение на несуществующую ветку запрещено."""
    validator = ConsistencyValidator()
    branches = {}
    
    is_valid, reason = validator.validate_branch_switch("main", "nonexistent", branches)
    assert is_valid is False
    assert reason == "target_branch_not_found"


def test_consistency_validator_compatible_branches():
    """Проверяет что ветки от одной точки совместимы."""
    validator = ConsistencyValidator()
    
    branches = {
        "p1_alt1": BranchInfo("p1_alt1", "p1", "main", "Response 1", time.time()),
        "p1_alt2": BranchInfo("p1_alt2", "p1", "main", "Response 2", time.time())
    }
    
    is_valid, reason = validator.validate_branch_switch("p1_alt1", "p1_alt2", branches)
    assert is_valid is True
    assert reason == "compatible_branches"


def test_get_branch_info():
    """Проверяет получение информации о ветке."""
    manager = RealityManager()
    
    branch_id = manager.create_branch("p1", "Alternative response", time.time())
    info = manager.get_branch_info(branch_id)
    
    assert info is not None
    assert info.branch_id == branch_id
    assert info.point_id == "p1"
    assert info.parent_branch == "main"
    assert "Alternative" in info.response


def test_branch_response_truncation():
    """Проверяет обрезку длинных ответов."""
    manager = RealityManager()
    
    long_response = "A" * 300
    branch_id = manager.create_branch("p1", long_response, time.time())
    
    info = manager.get_branch_info(branch_id)
    assert len(info.response) == 200
