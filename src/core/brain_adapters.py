"""Brain backend adapters implementing BrainBackend Protocol.

Phase 1: Non-invasive introduction. Existing code can continue using old Brain.
Later phases will wire these into a facade / factory.
"""
from __future__ import annotations
from typing import Optional, Dict, Any
from .ports import BrainBackend

try:  # attempt local module relative imports only
    from .brain import Brain as _Gpt2Brain  # type: ignore
except Exception:  # pragma: no cover
    _Gpt2Brain = None  # type: ignore

try:
    from .saiga_backend import SaigaBrain as _SaigaBrain  # type: ignore
except Exception:  # pragma: no cover
    _SaigaBrain = None  # type: ignore

try:
    from .mock_backend import FastMockBrain as _FastMockBrain
except Exception:  # pragma: no cover
    _FastMockBrain = None  # type: ignore

class GPT2BrainAdapter(BrainBackend):
    def __init__(self, pretrained_path: Optional[str] = None):
        if _Gpt2Brain is None:
            raise RuntimeError('GPT2 backend not available')
        self._impl = _Gpt2Brain(pretrained_path=pretrained_path)

    # delegate attributes expected by Protocol
    @property
    def generation_mode(self) -> str:  # type: ignore[override]
        return self._impl.generation_mode

    @generation_mode.setter
    def generation_mode(self, val: str) -> None:  # protocol attr
        self._impl.generation_mode = val

    @property
    def last_surprise(self) -> Optional[float]:  # type: ignore[override]
        return getattr(self._impl, 'last_surprise', None)

    @property
    def last_surprise_source(self) -> str:  # type: ignore[override]
        return getattr(self._impl, 'last_surprise_source', 'none')

    @property
    def last_surprise_reason(self) -> str:  # type: ignore[override]
        return getattr(self._impl, 'last_surprise_reason', 'none')

    def set_generation_mode(self, mode: str) -> None:
        self._impl.set_generation_mode(mode)

    def get_generation_params(self, input_length: int, internal_state: Optional[Dict[str, Any]] = None):
        return self._impl.get_generation_params(input_length, internal_state=internal_state)

    def think(self, observation: str, memory_context: str = "", internal_state: Optional[Dict[str, Any]] = None, step_id: Optional[str] = None) -> str:
        return self._impl.think(observation, memory_context=memory_context, internal_state=internal_state, step_id=step_id)

class SaigaBrainAdapter(BrainBackend):
    def __init__(self, pretrained_path: str, n_ctx: int = 2000):
        if _SaigaBrain is None:
            raise RuntimeError('Saiga backend not available')
        self._impl = _SaigaBrain(pretrained_path=pretrained_path, n_ctx=n_ctx)

    @property
    def generation_mode(self) -> str:  # type: ignore[override]
        return self._impl.generation_mode

    @generation_mode.setter
    def generation_mode(self, val: str) -> None:
        self._impl.generation_mode = val

    @property
    def last_surprise(self) -> Optional[float]:  # type: ignore[override]
        return getattr(self._impl, 'last_surprise', None)

    @property
    def last_surprise_source(self) -> str:  # type: ignore[override]
        return getattr(self._impl, 'last_surprise_source', 'none')

    @property
    def last_surprise_reason(self) -> str:  # type: ignore[override]
        return getattr(self._impl, 'last_surprise_reason', 'none')

    def set_generation_mode(self, mode: str) -> None:
        self._impl.set_generation_mode(mode)

    def get_generation_params(self, input_length: int, internal_state: Optional[Dict[str, Any]] = None):
        return self._impl.get_generation_params(input_length, internal_state=internal_state)

    def think(self, observation: str, memory_context: str = "", internal_state: Optional[Dict[str, Any]] = None, step_id: Optional[str] = None) -> str:
        return self._impl.think(observation, memory_context=memory_context, internal_state=internal_state, step_id=step_id)

class MockBrainAdapter(BrainBackend):
    def __init__(self, responses=None, surprise_sequence=None):
        if _FastMockBrain is None:
            raise RuntimeError('FastMockBrain not available')
        self._impl = _FastMockBrain(responses=responses, surprise_sequence=surprise_sequence)

    @property
    def generation_mode(self) -> str:  # type: ignore[override]
        return self._impl.generation_mode

    @generation_mode.setter
    def generation_mode(self, val: str) -> None:
        self._impl.generation_mode = val

    @property
    def last_surprise(self) -> Optional[float]:  # type: ignore[override]
        return getattr(self._impl, 'last_surprise', None)

    @property
    def last_surprise_source(self) -> str:  # type: ignore[override]
        return getattr(self._impl, 'last_surprise_source', 'mock')

    @property
    def last_surprise_reason(self) -> str:  # type: ignore[override]
        return getattr(self._impl, 'last_surprise_reason', 'ok')

    def set_generation_mode(self, mode: str) -> None:
        self._impl.set_generation_mode(mode)

    def get_generation_params(self, input_length: int, internal_state: Optional[Dict[str, Any]] = None):
        return self._impl.get_generation_params(input_length, internal_state=internal_state)

    def think(self, observation: str, memory_context: str = "", internal_state: Optional[Dict[str, Any]] = None, step_id: Optional[str] = None) -> str:
        return self._impl.think(observation, memory_context=memory_context, internal_state=internal_state, step_id=step_id)

__all__ = [
    'GPT2BrainAdapter', 'SaigaBrainAdapter', 'MockBrainAdapter'
]
