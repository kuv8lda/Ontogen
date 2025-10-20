"""Thread Guard Integration Hardening (T-P1-023)

Мониторинг количества потоков и автоматическое отключение фоновых задач при превышении лимитов.
"""

import threading
import logging

logger = logging.getLogger('ontogen.thread_guard')

_background_disabled = False
_last_soft_warning_count = 0


def check_thread_count(soft_limit: int, hard_limit: int) -> dict:
    """Проверяет количество активных потоков и возвращает статус.
    
    Args:
        soft_limit: порог для предупреждения
        hard_limit: порог для отключения фоновых задач
        
    Returns:
        dict с полями: count, soft_exceeded, hard_exceeded, action_needed
    """
    count = threading.active_count()
    return {
        'count': count,
        'soft_exceeded': count >= soft_limit,
        'hard_exceeded': count >= hard_limit,
        'action_needed': count >= hard_limit and not _background_disabled,
        'soft_limit': soft_limit,
        'hard_limit': hard_limit
    }


def apply_thread_guard_action(status: dict, config_module=None) -> bool:
    """Применяет действия при превышении лимитов потоков.
    
    Args:
        status: результат check_thread_count()
        config_module: модуль config для изменения флагов (опционально)
        
    Returns:
        True если были применены действия
    """
    global _background_disabled, _last_soft_warning_count
    
    actions_applied = False
    
    # Soft limit: логируем предупреждение
    if status.get('soft_exceeded') and not status.get('hard_exceeded'):
        if status['count'] != _last_soft_warning_count:
            try:
                from .logging_bootstrap import get_logger
                get_logger().warning(
                    'thread.guard.soft',
                    count=status['count'],
                    soft_limit=status.get('soft_limit'),
                    recommendation='Consider: ONT_MEMORY_TFIDF_BACKGROUND_REBUILD=0'
                )
            except Exception:
                logger.warning(f"thread.guard.soft: {status['count']} threads")
            _last_soft_warning_count = status['count']
            actions_applied = True
    
    # Hard limit: отключаем фоновые rebuild
    if status['action_needed']:
        _background_disabled = True
        if config_module:
            try:
                config_module.MEMORY_TFIDF_BACKGROUND_REBUILD = False
            except Exception:
                pass
        try:
            from .logging_bootstrap import get_logger
            get_logger().warning(
                'thread.guard.hard',
                count=status['count'],
                hard_limit=status.get('hard_limit'),
                action='disabled_background_rebuild'
            )
        except Exception:
            logger.warning(f"thread.guard.hard: disabled background rebuild at {status['count']} threads")
        actions_applied = True
    
    return actions_applied


def is_background_disabled() -> bool:
    """Проверяет отключены ли фоновые задачи."""
    return _background_disabled


def reset_guard_state():
    """Сброс состояния guard (для тестов)."""
    global _background_disabled, _last_soft_warning_count
    _background_disabled = False
    _last_soft_warning_count = 0
