"""Surprisal service (initial minimal adapter).

Purpose: decouple surprisal normalization logic from Saiga backend so we can:
- Unit test normalization independently
- Swap strategies (direct logprobs, heuristic, language-model free fallback)
- Avoid spreading surprise_source / reason string literals across code

Stage 1: Simple implementation using provided logprobs if available.
Future: add entropy-based fallback, rolling calibration, scaling config.
"""
from __future__ import annotations
from typing import List, Optional, Dict, Any
from .ports import SurprisalPort, JsonDict
import math

class BasicSurprisalService(SurprisalPort):
    def __init__(self, *, clamp_min: float = 0.0, clamp_max: float = 1.0, default_divisor: float = 8.0):
        self._clamp_min = clamp_min
        self._clamp_max = clamp_max
        self._default_divisor = default_divisor

    def compute(self, tokens: List[str], logprobs: Optional[List[float]] = None, *, meta: Optional[JsonDict] = None) -> JsonDict:
        if not tokens:
            return {'value': None, 'source': 'none', 'reason': 'no_tokens'}
        if logprobs and len(logprobs) != len(tokens):
            return {'value': None, 'source': 'backend_logprobs', 'reason': 'mismatch_lengths'}
        try:
            if logprobs:
                # logprobs usually negative (log p). Convert to surprisal ~ -mean(log p)/divisor then clamp.
                neg_mean = -sum(logprobs) / len(logprobs)
                raw = neg_mean / (self._default_divisor if self._default_divisor > 0 else 1.0)
                val = max(self._clamp_min, min(self._clamp_max, raw))
                return {'value': val, 'source': 'backend_logprobs', 'reason': 'ok'}
            # fallback heuristic: approximate using average token length entropy proxy
            avg_len = sum(len(t) for t in tokens) / len(tokens)
            # crude transform: more characters -> slightly lower surprisal (informational density heuristic)
            heuristic = 0.6 - 0.02 * (avg_len - 4)
            val = max(self._clamp_min, min(self._clamp_max, heuristic))
            return {'value': val, 'source': 'heuristic_char_len', 'reason': 'no_logprobs'}
        except Exception as e:  # defensive
            return {'value': None, 'source': 'error', 'reason': f'error:{type(e).__name__}'}

__all__ = ['BasicSurprisalService']
