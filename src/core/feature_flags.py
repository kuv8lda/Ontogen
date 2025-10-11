"""Centralized feature flags access layer.

Goals (T-P1-011):
  - Single authoritative place to read ONT_* and related env flags.
  - In-process caching (avoid repeated os.getenv overhead & scattered logic).
  - Explicit defaults documented here (mirrors current behavior in config / code paths).
  - Graceful invalidation for tests (invalidate()).

Usage:
  from src.core.feature_flags import flags
  if flags.gen_mapping_v2(): ...

Design notes:
  * For boolean flags we treat values in ('1','true','True','yes','on') as True.
  * Unknown / malformed → default (False unless specified).
  * Provide typed getters rather than exposing raw dict to reduce accidental misuse.

Extensibility:
  - Add new flag name + getter + entry in _SPEC list (name, env, type, default, doc).
  - Update docs/feature_flags.md accordingly.

Thread safety:
  - Reads are atomic (dict copy) after initial population; coarse-grained lock on invalidate.
"""
from __future__ import annotations
import os, threading
from dataclasses import dataclass
from typing import Any, Dict, Callable

_TRUE_SET = {'1','true','True','yes','on','Y','y'}
_LOCK = threading.RLock()
_CACHE: Dict[str, Any] = {}
_INITIALIZED = False

@dataclass(frozen=True)
class _FlagSpec:
    name: str          # internal accessor name
    env: str           # environment variable
    kind: str          # 'bool' | 'str' | 'int' | 'float'
    default: Any
    doc: str

_SPEC = [
    _FlagSpec('metrics_unified_enable', 'ONT_METRICS_UNIFIED_ENABLE', 'bool', False, 'Enable unified metrics emitter (JSONL).'),
    _FlagSpec('metrics_unified_csv', 'ONT_METRICS_UNIFIED_CSV', 'bool', False, 'Also emit unified metrics CSV.'),
    _FlagSpec('gen_mapping_v2', 'ONT_GEN_MAPPING_V2', 'bool', False, 'Use generation mapping v2 (sigmoid) instead of baseline v1.'),
    _FlagSpec('surprise_port_enabled', 'ONT_SURPRISE_PORT_ENABLED', 'bool', False, 'Enable SurprisePort abstraction (surprisal computation).'),
    _FlagSpec('enable_semantic_emb', 'ONT_ENABLE_SEMANTIC_EMB', 'bool', True, 'Master enable for semantic embedding path (alias for existing semantic params).'),
]

def _coerce(spec: _FlagSpec, raw: str | None):
    if raw is None:
        return spec.default
    try:
        if spec.kind == 'bool':
            return raw in _TRUE_SET
        if spec.kind == 'int':
            return int(raw)
        if spec.kind == 'float':
            return float(raw)
        return raw  # str
    except Exception:
        return spec.default

def _populate():
    global _INITIALIZED
    if _INITIALIZED:
        return
    with _LOCK:
        if _INITIALIZED:
            return
        for spec in _SPEC:
            _CACHE[spec.name] = _coerce(spec, os.getenv(spec.env))
        _INITIALIZED = True

# Public API

def invalidate():
    """Invalidate cache (tests or dynamic reconfiguration)."""
    global _INITIALIZED
    with _LOCK:
        _CACHE.clear()
        _INITIALIZED = False

# Typed accessors

def metrics_unified_enable() -> bool:
    _populate(); return bool(_CACHE['metrics_unified_enable'])

def metrics_unified_csv() -> bool:
    _populate(); return bool(_CACHE['metrics_unified_csv'])

def gen_mapping_v2() -> bool:
    _populate(); return bool(_CACHE['gen_mapping_v2'])

def surprise_port_enabled() -> bool:
    _populate(); return bool(_CACHE['surprise_port_enabled'])

def enable_semantic_emb() -> bool:
    _populate(); return bool(_CACHE['enable_semantic_emb'])

# Introspection utility

def snapshot() -> Dict[str, Any]:
    """Return current resolved flag values (without modifying them)."""
    _populate(); return dict(_CACHE)

__all__ = [
    'metrics_unified_enable','metrics_unified_csv','gen_mapping_v2','surprise_port_enabled',
    'enable_semantic_emb','invalidate','snapshot'
]
