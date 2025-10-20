"""Bootstrap utilities for LoggingPort adapters.

Provides get_logger() returning a singleton LoggingPort implementation.
Composition strategy: broadcast to multiple adapters (console + file) if both enabled.
Environment variables:
  ONT_LOG_DIR: override log directory for FileLoggingAdapter
  ONT_LOG_DISABLE_CONSOLE=1: disable console adapter
  ONT_LOG_DISABLE_FILE=1: disable file adapter

Failure policy: if file adapter fails to init, fallback to console only.
"""
from __future__ import annotations
import os
import threading
from typing import Any, Mapping, Iterable
from .ports import LoggingPort
from .logging_adapters import ConsoleLoggingAdapter, FileLoggingAdapter
from .logging_noise_guard import LoggingNoiseGuard

_lock = threading.RLock()
_logger_singleton: LoggingPort | None = None
_noise_guard: LoggingNoiseGuard | None = None


class _BroadcastLogger(LoggingPort):
    def __init__(self, delegates: Iterable[LoggingPort], noise_guard: LoggingNoiseGuard | None = None):
        self._delegates = list(delegates)
        self._noise_guard = noise_guard

    def log_metric_row(self, row: Mapping[str, Any]) -> None:
        for d in self._delegates:
            try:
                d.log_metric_row(row)
            except Exception:
                pass

    def log_dynamics_row(self, row: Mapping[str, Any]) -> None:
        for d in self._delegates:
            try:
                d.log_dynamics_row(row)
            except Exception:
                pass

    def debug(self, msg: str, *args: Any, **kwargs: Any) -> None:
        for d in self._delegates:
            try:
                d.debug(msg, *args, **kwargs)
            except Exception:
                pass

    def info(self, msg: str, *args: Any, **kwargs: Any) -> None:
        # Check noise budget if guard enabled
        if self._noise_guard and not self._noise_guard.check(msg):
            return  # Suppressed
        for d in self._delegates:
            try:
                d.info(msg, *args, **kwargs)
            except Exception:
                pass

    def warning(self, msg: str, *args: Any, **kwargs: Any) -> None:
        # Check noise budget if guard enabled
        if self._noise_guard and not self._noise_guard.check(msg):
            return  # Suppressed
        for d in self._delegates:
            try:
                d.warning(msg, *args, **kwargs)
            except Exception:
                pass

    def error(self, msg: str, *args: Any, **kwargs: Any) -> None:
        for d in self._delegates:
            try:
                d.error(msg, *args, **kwargs)
            except Exception:
                pass


def get_logger() -> LoggingPort:
    global _logger_singleton, _noise_guard
    if _logger_singleton is not None:
        return _logger_singleton
    with _lock:
        if _logger_singleton is not None:
            return _logger_singleton
        
        # Initialize noise guard if enabled
        if os.getenv('ONT_LOGGING_NOISE_GUARD', '0') in ('1', 'true', 'True'):
            window = float(os.getenv('ONT_LOGGING_NOISE_WINDOW_SEC', '60'))
            limit = int(os.getenv('ONT_LOGGING_NOISE_LIMIT', '100'))
            _noise_guard = LoggingNoiseGuard(window_sec=window, max_events_per_window=limit)
        
        delegates: list[LoggingPort] = []
        if os.getenv('ONT_LOG_DISABLE_CONSOLE', '0') not in ('1', 'true', 'True'):
            delegates.append(ConsoleLoggingAdapter())
        if os.getenv('ONT_LOG_DISABLE_FILE', '0') not in ('1', 'true', 'True'):
            file_added = False
            try:
                delegates.append(FileLoggingAdapter())
                file_added = True
            except Exception as e:
                # Emit diagnostic so tests can see root cause
                try:
                    print('{"level":"ERROR","msg":"file_adapter.init_failed","err":"%s"}' % str(e).replace('"','\\"'))
                except Exception:
                    pass
            # Second attempt (defensive) if first failed (maybe race creating dir) 
            if not file_added:
                try:
                    delegates.append(FileLoggingAdapter())
                except Exception:
                    pass
        if not delegates:
            delegates.append(ConsoleLoggingAdapter())
        _logger_singleton = delegates[0] if len(delegates) == 1 else _BroadcastLogger(delegates, _noise_guard)
        return _logger_singleton

def _reset_logger_for_tests() -> None:  # pragma: no cover - utility for tests
    """Reset singleton so tests can reinitialize adapters (e.g. after env var changes)."""
    global _logger_singleton, _noise_guard
    with _lock:
        _logger_singleton = None
        _noise_guard = None

def get_noise_guard() -> LoggingNoiseGuard | None:
    """Get current noise guard instance (for testing/monitoring)"""
    return _noise_guard

__all__ = ['get_logger', '_reset_logger_for_tests']