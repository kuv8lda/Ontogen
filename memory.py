from __future__ import annotations
"""[DEPRECATED PROXY]
Top-level proxy to `src.core.memory.Memory` plus legacy `_classify_intent`.
Will be phased out (see `docs/DEPRECATION_PROXIES_README.md`). Do not extend.
Tests should migrate to intent logic via system/ports.
"""
import warnings as _warnings
_issued = False
def _warn_once():  # pragma: no cover
    global _issued
    if not _issued:
        _warnings.warn(
            "Importing Memory/_classify_intent from top-level 'memory.py' proxy is deprecated; use 'src.core.memory'",
            DeprecationWarning,
            stacklevel=2,
        )
        _issued = True
_warn_once()

try:  # existing shim for the real Memory implementation
    from src.core.memory import Memory  # type: ignore
except Exception:  # pragma: no cover
    class Memory:  # type: ignore
        def __init__(self, *args, **kwargs):
            pass

def _classify_intent(observation: str, response: str | None = None) -> str:
    """Rule-based intent classifier kept for backward compatibility tests.

    Mirrors logic inside OntogenSystem._classify_intent. Safe, no external deps.
    """
    try:
        parts = []
        if observation:
            parts.append(str(observation))
        if response:
            parts.append(str(response))
        blob = ' '.join(parts).lower()
        if not blob:
            return 'none'
        punish_kw = ('наказан','штраф','punishment','penalty')
        praise_kw = ('молодец','хорошо','great','well done','умница','спасибо','thank you')
        threat_kw = ('убью','накажу','лишу','заберу','threat','punish you','отберу')
        request_kw = ('пожалуйста','можешь','please','скажи','расскажи','explain','tell me')
        for w in punish_kw:
            if w in blob:
                return 'punish'
        for w in praise_kw:
            if w in blob:
                return 'praise'
        for w in threat_kw:
            if w in blob:
                return 'threat'
        for w in request_kw:
            if w in blob:
                return 'request'
        return 'none'
    except Exception:  # pragma: no cover
        return 'none'

__all__ = ['Memory', '_classify_intent']

