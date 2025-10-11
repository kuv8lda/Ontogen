"""Early structured log sink initialization.

Purpose:
  - Гарантировать создание файлового лог-синк (events.log) до эмиссии первых
    системных событий (system.init, config.validation.* и т.п.).
  - Избежать потери самых ранних структурированных событий при гонке импортов.

Usage:
  from src.core.logging_early import init_early_logging
  init_early_logging()

Idempotent: повторные вызовы безопасны.
"""
from __future__ import annotations

from threading import RLock
from .logging_bootstrap import get_logger

_init_lock = RLock()
_early_done = False


def init_early_logging(tag: str = 'bootstrap') -> None:
    """Ensure the file logging adapter is instantiated & file touched.

    Emits a single info event 'log.bootstrap' (one-time) so файл создаётся.
    Subsequent calls no-op.
    """
    global _early_done
    if _early_done:
        return
    with _init_lock:
        if _early_done:  # double-checked
            return
        try:
            lg = get_logger()
            try:
                lg.info('log.bootstrap', tag=tag)
            except Exception:
                pass
        finally:
            _early_done = True

__all__ = ['init_early_logging']
