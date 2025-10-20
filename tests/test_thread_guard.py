"""Tests for Thread Guard Integration Hardening (T-P1-023)"""

import pytest
from src.core.thread_guard import (
    check_thread_count,
    apply_thread_guard_action,
    is_background_disabled,
    reset_guard_state
)


@pytest.fixture(autouse=True)
def reset_state():
    """Сброс состояния guard перед каждым тестом"""
    reset_guard_state()
    yield
    reset_guard_state()


def test_check_thread_count_below_limits():
    """Тест когда количество потоков ниже всех лимитов"""
    status = check_thread_count(soft_limit=1000, hard_limit=2000)
    
    assert status['count'] > 0
    assert status['soft_exceeded'] is False
    assert status['hard_exceeded'] is False
    assert status['action_needed'] is False


def test_check_thread_count_soft_exceeded():
    """Тест когда превышен soft limit"""
    status = check_thread_count(soft_limit=1, hard_limit=1000)
    
    assert status['soft_exceeded'] is True
    assert status['hard_exceeded'] is False
    assert status['action_needed'] is False


def test_check_thread_count_hard_exceeded():
    """Тест когда превышен hard limit"""
    # Используем очень низкие лимиты чтобы гарантированно превысить
    status = check_thread_count(soft_limit=1, hard_limit=1)
    
    assert status['soft_exceeded'] is True
    assert status['hard_exceeded'] is True
    assert status['action_needed'] is True


def test_apply_action_soft_limit(capsys):
    """Тест применения действия при soft limit"""
    status = {
        'count': 150,
        'soft_exceeded': True,
        'hard_exceeded': False,
        'action_needed': False,
        'soft_limit': 120
    }
    
    result = apply_thread_guard_action(status)
    
    assert result is True
    captured = capsys.readouterr()
    assert 'thread.guard.soft' in captured.out
    assert '150' in captured.out


def test_apply_action_hard_limit(capsys):
    """Тест применения действия при hard limit"""
    status = {
        'count': 200,
        'soft_exceeded': True,
        'hard_exceeded': True,
        'action_needed': True,
        'hard_limit': 160
    }
    
    result = apply_thread_guard_action(status)
    
    assert result is True
    assert is_background_disabled() is True
    captured = capsys.readouterr()
    assert 'thread.guard.hard' in captured.out
    assert 'disabled_background_rebuild' in captured.out


def test_apply_action_hard_limit_with_config(capsys):
    """Тест применения действия с изменением config"""
    class MockConfig:
        MEMORY_TFIDF_BACKGROUND_REBUILD = True
    
    config = MockConfig()
    status = {
        'count': 200,
        'hard_exceeded': True,
        'action_needed': True
    }
    
    apply_thread_guard_action(status, config)
    
    assert config.MEMORY_TFIDF_BACKGROUND_REBUILD is False
    assert is_background_disabled() is True


def test_apply_action_idempotent(capsys):
    """Тест что повторное применение hard action идемпотентно"""
    status = {
        'count': 200,
        'hard_exceeded': True,
        'action_needed': True
    }
    
    # Первый вызов
    result1 = apply_thread_guard_action(status)
    assert result1 is True
    
    # Второй вызов - action_needed должен быть False
    status['action_needed'] = False
    result2 = apply_thread_guard_action(status)
    assert result2 is False


def test_no_action_below_limits():
    """Тест что действия не применяются ниже лимитов"""
    status = {
        'count': 50,
        'soft_exceeded': False,
        'hard_exceeded': False,
        'action_needed': False
    }
    
    result = apply_thread_guard_action(status)
    assert result is False
    assert is_background_disabled() is False


def test_soft_warning_deduplication(capsys):
    """Тест что soft warning не дублируется для одного count"""
    status = {
        'count': 150,
        'soft_exceeded': True,
        'hard_exceeded': False,
        'action_needed': False
    }
    
    # Первый вызов
    apply_thread_guard_action(status)
    captured1 = capsys.readouterr()
    assert 'thread.guard.soft' in captured1.out
    
    # Второй вызов с тем же count
    apply_thread_guard_action(status)
    captured2 = capsys.readouterr()
    assert 'thread.guard.soft' not in captured2.out
    
    # Третий вызов с другим count
    status['count'] = 151
    apply_thread_guard_action(status)
    captured3 = capsys.readouterr()
    assert 'thread.guard.soft' in captured3.out
