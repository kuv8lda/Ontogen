"""SurprisePort abstraction (T-P1-012).

Goals:
  - Decouple surprisal acquisition + normalization from core update loop.
  - Provide a stable interface for computing both raw surprise (unbounded or wide range)
    and derived prediction_error (normalized 0..1) used by curiosity coupling.
  - Centralize logging + reason/source normalization (future: integrate existing surprisal_service logic).

Terminology:
  surprise_raw:  float | None  -> direct value from backend/service (could be any non-negative, typical scale 0..50)
  surprise_norm: float | None  -> surprise_raw / divisor, clamped to [0,1]
  prediction_error: alias of surprise_norm for now (later may diverge if we introduce expectation modeling)

Design decisions:
  * Thread-safety: single-threaded update expectation inside core loop; minimal locking for getters.
  * Fail-soft: any exception during compute() yields last values unchanged + structured log event.
  * Extensibility hooks: _compute_from_backend(), _normalize(), _log_event().

Public API:
  sp = SurprisePort(divisor: float = 20.0, struct_logger: Optional[Any] = None)
  sp.acquire(brain, tokens: list[str] | None, logprobs: list[float] | None) -> dict
      Returns dict with keys: surprise_raw, surprise_norm, prediction_error, source, reason.
      Updates internal last_* fields.
  sp.get_last() -> dict (snapshot of last_* values)
  sp.reset() -> clears stored values.

Integration plan (core):
  1. Instantiate SurprisePort when feature_flags.surprise_port_enabled() is True.
  2. Replace _acquire_surprise usage: call surprise_port.acquire(...). Keep legacy path if flag off.
  3. Use sp.get_last()['prediction_error'] where prediction_error currently derived from _last_surprise.
  4. Unified metrics: feed prediction_error from SurprisePort; keep original surprise field for continuity.

Future evolution:
  - Distinguish prediction_error via model of expected token distribution (not simple normalization).
  - Add separate reason taxonomy doc (map to surprisal_reasons normalization).
  - Support rolling variance & adaptive divisor.

"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Optional, Dict
import threading

__all__ = ["SurprisePort"]

@dataclass
class SurpriseSnapshot:
    surprise_raw: Optional[float]
    surprise_norm: Optional[float]
    prediction_error: Optional[float]
    source: str
    reason: str

class SurprisePort:
    """Encapsulates surprisal acquisition + normalization.

    Safe for single-threaded updates; getters are lock-protected for potential future multi-thread use.
    """
    def __init__(self, divisor: float = 20.0, struct_logger: Any | None = None):
        self._divisor = divisor if divisor > 0 else 20.0
        self._struct_logger = struct_logger
        self._lock = threading.RLock()
        self._last_raw: Optional[float] = None
        self._last_norm: Optional[float] = None
        self._last_prediction_error: Optional[float] = None
        self._last_source: str = 'none'
        self._last_reason: str = 'none'

    # ------------- Internal helpers -------------
    def _normalize(self, value: float | None) -> float | None:
        if value is None:
            return None
        try:
            v = float(value)
            if v < 0:
                v = 0.0
            norm = v / self._divisor
            if norm < 0.0:
                norm = 0.0
            if norm > 1.0:
                norm = 1.0
            return norm
        except Exception:
            return None

    def _log(self, event: str, **fields):  # pragma: no cover - logging paths
        lg = getattr(self, '_struct_logger', None)
        if lg:
            try:
                lg.info(event, **fields)
            except Exception:
                pass

    # ------------- Public API -------------
    def acquire(self, brain: Any, tokens: list[str] | None = None, logprobs: list[float] | None = None) -> Dict[str, Any]:
        """Acquire surprise from backend-like brain object.

        For now we reuse brain.last_surprise (legacy path). Future: compute from tokens/logprobs when available.
        """
        raw = None
        source = 'none'
        reason = 'backend_last_surprise'
        try:
            raw = getattr(brain, 'last_surprise', None)
            if raw is not None:
                raw = float(raw)
                source = getattr(brain, 'last_surprise_source', 'backend')
                reason = getattr(brain, 'last_surprise_reason', 'ok')
        except Exception as e:  # noqa: BLE001
            self._log('surprise.port.acquire.error', err=str(e))
            raw = None
        norm = self._normalize(raw)
        with self._lock:
            self._last_raw = raw
            self._last_norm = norm
            # For now prediction_error == norm (placeholder for future divergence)
            self._last_prediction_error = norm
            self._last_source = source
            self._last_reason = reason
        out = {
            'surprise_raw': raw,
            'surprise_norm': norm,
            'prediction_error': norm,
            'source': source,
            'reason': reason,
        }
        return out

    def get_last(self) -> SurpriseSnapshot:
        with self._lock:
            return SurpriseSnapshot(
                surprise_raw=self._last_raw,
                surprise_norm=self._last_norm,
                prediction_error=self._last_prediction_error,
                source=self._last_source,
                reason=self._last_reason,
            )

    def reset(self):
        with self._lock:
            self._last_raw = None
            self._last_norm = None
            self._last_prediction_error = None
            self._last_source = 'none'
            self._last_reason = 'none'

    def snapshot(self) -> Dict[str, Any]:
        s = self.get_last()
        return {
            'surprise_raw': s.surprise_raw,
            'surprise_norm': s.surprise_norm,
            'prediction_error': s.prediction_error,
            'source': s.source,
            'reason': s.reason,
            'divisor': self._divisor,
        }
