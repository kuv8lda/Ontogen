"""Configuration validation utilities (P1 stability).

Fail-soft philosophy: never raise hard exceptions for out-of-range values; log
warnings and clamp to safe defaults so the system can still start. This keeps
early executions resilient while surfacing misconfiguration.

Call validate_config() early in startup (runner) after importing config.

Rules (conservative):
  - 0 <= SEMANTIC_NOVELTY_ALPHA <= 1 (clamp)
  - 0.0 < EMOTION_DECAY_FAST < 1.0 (else reset to 0.95)
  - 0.0 < MOOD_DECAY_SLOW < 1.0 (else reset to 0.995)
  - SENTIMENT_TIMEOUT_SEC >= 0
  - MEMORY_SEMANTIC_REBUILD_FRACTION in (0, 1] (clamp)
  - MEMORY_SEMANTIC_REBUILD_MIN_NEW >= 0
  - THREAD_* limits >= 0
  - USER_INPUT_MAX_LEN >= 100 (too low harms interaction) and <= 20000 (safety)
  - USER_INPUT_WARN_LEN <= USER_INPUT_MAX_LEN (adjust if needed)

The function returns a dict of adjustments for optional higher-level logging/tests.
"""
from __future__ import annotations

from typing import Dict, Any

def validate_config(logger=None) -> Dict[str, Any]:
    import config  # local import to get runtime values
    adjustments: Dict[str, Any] = {}

    def _log(level: str, msg: str, **kv):  # small indirection to avoid logger dependency
        if logger is not None:
            try:
                getattr(logger, level)(msg, **kv)  # type: ignore
            except Exception:
                pass
        else:
            # fallback: print minimal (avoid importing logging here to keep it lightweight)
            try:
                print(f"[config.validate][{level}] {msg} {kv}")
            except Exception:
                pass

    # Helper to clamp numeric attributes in config module
    def _clamp_attr(name: str, lo, hi, default=None, strict_positive=False):
        try:
            val = getattr(config, name)
        except Exception:
            return
        orig = val
        try:
            if strict_positive and val <= 0:
                raise ValueError('non-positive')
            if val < lo:
                val = lo
            if val > hi:
                val = hi
        except Exception:
            if default is not None:
                val = default
        if val != orig:
            try:
                setattr(config, name, val)
            except Exception:
                return
            adjustments[name] = {'old': orig, 'new': val}
            _log('warning', 'config.adjusted', key=name, old=orig, new=val)

    # SEMANTIC_NOVELTY_ALPHA
    _clamp_attr('SEMANTIC_NOVELTY_ALPHA', 0.0, 1.0, default=0.6)
    # Decays
    _clamp_attr('EMOTION_DECAY_FAST', 0.0001, 0.9999, default=0.95, strict_positive=True)
    _clamp_attr('MOOD_DECAY_SLOW', 0.0001, 0.9999, default=0.995, strict_positive=True)
    # Fraction
    _clamp_attr('MEMORY_SEMANTIC_REBUILD_FRACTION', 1e-6, 1.0, default=0.15)
    # Min new docs (non-negative)
    try:
        if getattr(config, 'MEMORY_SEMANTIC_REBUILD_MIN_NEW') < 0:  # type: ignore[attr-defined]
            old = getattr(config, 'MEMORY_SEMANTIC_REBUILD_MIN_NEW')
            setattr(config, 'MEMORY_SEMANTIC_REBUILD_MIN_NEW', 0)
            adjustments['MEMORY_SEMANTIC_REBUILD_MIN_NEW'] = {'old': old, 'new': 0}
            _log('warning', 'config.adjusted', key='MEMORY_SEMANTIC_REBUILD_MIN_NEW', old=old, new=0)
    except Exception:
        pass
    # THREAD limits
    for name, dflt in [('THREAD_SOFT_LIMIT', 120), ('THREAD_DISABLE_BACKGROUND_AT', 160)]:
        try:
            val = getattr(config, name)
            if val < 0:
                setattr(config, name, dflt)
                adjustments[name] = {'old': val, 'new': dflt}
                _log('warning', 'config.adjusted', key=name, old=val, new=dflt)
        except Exception:
            pass
    # Sentiment timeout
    try:
        if getattr(config, 'SENTIMENT_TIMEOUT_SEC') < 0:  # type: ignore[attr-defined]
            old = config.SENTIMENT_TIMEOUTSEC  # type: ignore[attr-defined]
            config.SENTIMENT_TIMEOUT_SEC = 0.0  # type: ignore[attr-defined]
            adjustments['SENTIMENT_TIMEOUT_SEC'] = {'old': old, 'new': 0.0}
            _log('warning', 'config.adjusted', key='SENTIMENT_TIMEOUT_SEC', old=old, new=0.0)
    except Exception:
        pass
    # User input bounds
    try:
        max_len = getattr(config, 'USER_INPUT_MAX_LEN')
        warn_len = getattr(config, 'USER_INPUT_WARN_LEN')
        changed = False
        orig_max, orig_warn = max_len, warn_len
        if max_len < 100:
            max_len = 100
            changed = True
        elif max_len > 20000:
            max_len = 20000
            changed = True
        if warn_len > max_len:
            warn_len = int(max_len * 0.8)
            changed = True
        if changed:
            setattr(config, 'USER_INPUT_MAX_LEN', max_len)
            setattr(config, 'USER_INPUT_WARN_LEN', warn_len)
            adjustments['USER_INPUT_LIMITS'] = {'old': (orig_warn, orig_max), 'new': (warn_len, max_len)}
            _log('warning', 'config.adjusted', key='USER_INPUT_LIMITS', old=(orig_warn, orig_max), new=(warn_len, max_len))
    except Exception:
        pass

    # Return adjustments for optional external inspection
    return adjustments

__all__ = ['validate_config']
