"""Simple shutdown registry for graceful termination of background resources.

Components can register idempotent callables that will be invoked (in order) on
explicit shutdown or atexit. Designed to be lightweight and resilient: all
exceptions are caught and logged; failure of one hook does not block others.

Priority rationale: Task 9 (graceful shutdown) — centralizes cleanup instead of
scattering atexit handlers across modules.
"""
from __future__ import annotations

from typing import Callable, List, Tuple
import threading
import atexit
import time
import logging

_LOCK = threading.RLock()
_HOOKS: List[Tuple[int, str, Callable[[], None]]] = []  # (order, name, func)
_RAN = False


def register_shutdown_callable(name: str, func: Callable[[], None], order: int = 100) -> None:
    """Register a shutdown callable.

    order: lower values execute earlier. Duplicate names allowed (not de-duped) but
    generally discouraged. Thread-safe.
    """
    with _LOCK:
        _HOOKS.append((int(order), name, func))
        _HOOKS.sort(key=lambda x: x[0])


def run_shutdown(logger=None, timeout_sec: float = 0.0) -> None:
    """Execute all registered shutdown callables once.

    timeout_sec currently unused (placeholder for future parallel execution / budget).
    """
    global _RAN
    with _LOCK:
        if _RAN:
            return
        _RAN = True
        hooks = list(_HOOKS)
    lg = logger
    if lg is None:
        try:
            from .logging_bootstrap import get_logger  # local import to avoid cycles
            lg = get_logger()
        except Exception:
            lg = logging.getLogger('ontogen.shutdown')
    start = time.time()
    for order, name, func in hooks:
        t0 = time.time()
        try:
            lg.info('shutdown.hook.start', name=name, order=order)  # type: ignore[arg-type]
        except Exception:
            pass
        try:
            func()
            dur = time.time() - t0
            try:
                lg.info('shutdown.hook.done', name=name, order=order, duration=round(dur, 4))  # type: ignore[arg-type]
            except Exception:
                pass
        except Exception as e:  # noqa: BLE001
            try:
                lg.warning('shutdown.hook.fail', name=name, order=order, err=str(e))  # type: ignore[arg-type]
            except Exception:
                pass
    try:
        lg.info('shutdown.all.done', hooks=len(hooks), duration=round(time.time() - start, 4))  # type: ignore[arg-type]
    except Exception:
        pass


# Ensure hooks run at interpreter exit as a safety net
def _atexit_run():  # pragma: no cover - atexit behavior hard to unit-test deterministically
    try:
        run_shutdown()
    except Exception:
        pass


atexit.register(_atexit_run)
