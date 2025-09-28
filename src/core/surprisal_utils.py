"""Utilities to compute surprisal (mean negative log-prob) in a unified way.

Small, defensive helpers for extracting token-level log-probs and computing surprisal.
"""
from typing import List, Optional, Tuple, Any, Sequence
import math


def compute_surprisal_from_logprobs(logprobs: List[float]) -> Optional[float]:
    """Return mean negative log-prob (surprisal) or None for empty/invalid input."""
    if not logprobs:
        return None
    vals = []
    for x in logprobs:
        try:
            v = float(x)
            if math.isnan(v) or math.isinf(v):
                continue
            vals.append(v)
        except Exception:
            continue
    if not vals:
        return None
    return float(-sum(vals) / len(vals))


def slice_generated_tokens(prompt_ids: Optional[List[int]], full_ids: Optional[List[int]], max_tail: int = 128) -> Tuple[List[int], int]:
    if prompt_ids is None or full_ids is None:
        return [], 0
    try:
        p_len = len(prompt_ids)
        f_len = len(full_ids)
        if f_len <= p_len:
            return [], p_len
        gen = list(full_ids[p_len:])
        if len(gen) > max_tail:
            gen = gen[-max_tail:]
        return gen, p_len
    except Exception:
        try:
            return list(full_ids[-max_tail:]), max(0, len(full_ids) - max_tail)
        except Exception:
            return [], 0


def safe_extract_token_logprobs_from_matrix(logprob_matrix: Any, token_ids: List[int], offset: int = 0) -> List[float]:
    out: List[float] = []
    if logprob_matrix is None:
        return out
    for i, tok in enumerate(token_ids):
        row_idx = offset + i
        val = None
        try:
            val = logprob_matrix[row_idx][tok]
        except Exception:
            try:
                val = logprob_matrix[row_idx - 1][tok]
            except Exception:
                try:
                    row = logprob_matrix[row_idx]
                    if isinstance(row, dict):
                        val = row.get(tok)
                except Exception:
                    val = None
        try:
            if val is None:
                continue
            out.append(float(val))
        except Exception:
            continue
    return out


def take_last_n(seq: Optional[Sequence[Any]], n: int) -> List[Any]:
    """Return last n elements of a sequence defensively as list.

    Added to satisfy dynamic getattr usage in saiga_backend expecting this helper.
    If seq is None or n<=0 returns empty list. Never raises.
    """
    try:
        if not seq or n <= 0:
            return []
        if len(seq) <= n:
            return list(seq)
        return list(seq[-n:])  # type: ignore[index]
    except Exception:
        try:
            return list(seq)[-n:]  # type: ignore
        except Exception:
            return []
