"""Semantic Path Health Metric (T-P1-022)

Периодически логирует metrics.semantic_health для мониторинга состояния
семантического пути новизны.
"""
from __future__ import annotations
import time
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from .memory import Memory

def emit_semantic_health(memory: Memory, force: bool = False, 
                        interval_sec: float = 300.0) -> Optional[dict]:
    """Emit semantic health metric if interval passed.
    
    Returns dict if emitted, None otherwise.
    """
    if not hasattr(memory, '_last_semantic_health_ts'):
        memory._last_semantic_health_ts = 0.0  # type: ignore
    
    now = time.time()
    if not force and (now - memory._last_semantic_health_ts) < interval_sec:
        return None
    
    memory._last_semantic_health_ts = now  # type: ignore
    
    # Collect metrics
    enabled = bool(getattr(memory, '_semantic_model', None) is not None)
    fail_streak = int(getattr(memory, '_semantic_fail_consecutive', 0))
    
    # Average novelty from recent window
    avg_novelty = None
    try:
        recent = getattr(memory, '_semantic_recent_novelties', [])
        if recent:
            avg_novelty = round(sum(recent) / len(recent), 4)
    except Exception:
        avg_novelty = None
    
    health = {
        'enabled': enabled,
        'fail_streak': fail_streak,
        'avg_novelty_last_k': avg_novelty,
        'ts': now
    }
    
    # Emit via structured logger
    try:
        from .logging_bootstrap import get_logger
        logger = get_logger()
        logger.info('metrics.semantic_health', **health)
    except Exception:
        pass
    
    return health

__all__ = ['emit_semantic_health']
