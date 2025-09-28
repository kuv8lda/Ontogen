"""Лёгкий детерминированный backend для быстрых тестов без загрузки модели.

Использование:
    from src.core.mock_backend import FastMockBrain
    sys = OntogenSystem()
    sys.brain = FastMockBrain(responses=["OK"], surprise_sequence=[5.0])

Генерация:
    think(...) возвращает предопределённый ответ и устанавливает last_surprise.
"""
from __future__ import annotations
from typing import List, Optional, Dict, Any, Iterable
import itertools

class FastMockBrain:
    def __init__(self,
                 responses: Optional[Iterable[str]] = None,
                 surprise_sequence: Optional[Iterable[float]] = None,
                 mode: str = 'safe'):
        self._responses_cycle = itertools.cycle(list(responses) if responses else ["..."])
        self._surprise_cycle = itertools.cycle(list(surprise_sequence) if surprise_sequence else [0.0])
        self.generation_mode = mode
        self.last_surprise: Optional[float] = None
        self.last_surprise_source: str = 'mock'
        self.last_surprise_reason: str = 'ok'
        self.last_prefix_match_count: int = 0

    def set_generation_mode(self, mode: str):  # parity with Brain
        if mode in ('safe','creative'):
            self.generation_mode = mode

    def get_generation_params(self, input_length: int, internal_state: Optional[Dict[str, Any]] = None):
        # Return minimal dict; real scaling handled elsewhere
        return {
            'max_new_tokens': 5,
            'temperature': 0.1 if self.generation_mode == 'safe' else 0.8,
            'do_sample': False,
        }

    def think(self, observation: str, memory_context: str = "", internal_state=None, step_id: Optional[str] = None):
        resp = next(self._responses_cycle)
        self.last_surprise = float(next(self._surprise_cycle))
        return resp

    # Compatibility helpers used elsewhere (no-ops or simple fallbacks)
    def get_embedding(self, text: str):  # not needed in most tests
        return [0.0]

__all__ = ["FastMockBrain"]
