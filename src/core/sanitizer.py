"""Centralized text sanitation utilities (Stage P0).

Provides InputSanitizer with a static method sanitize used before storing
user/world/agent texts into memory. Based on logic originally embedded in
memory._sanitize_text with minor adjustments (exposed publicly and kept
backwards-compatible).

Rationale:
 - Single responsibility & reuse across memory and core.
 - Easier to unit test and evolve (e.g., adding URL stripping, unicode categories).
 - Prevents accidental divergence of sanitation rules.
"""
from __future__ import annotations
import re
from typing import Any

# Fail-safe upper bound (mirrors config.MEMORY_MAX_DOC_LENGTH if present; imported lazily)
_DEFAULT_MAX_LEN = 4000

class InputSanitizer:
    @staticmethod
    def sanitize(txt: Any, *, max_len: int | None = None) -> str:
        try:
            if not isinstance(txt, str):
                txt = str(txt)
            # remove zero-width / control except standard whitespace
            zero_width = {'\u200b','\u200c','\u200d','\ufeff'}
            txt = ''.join(c for c in txt if ((ord(c) >= 32 or c in '\n\r\t') and c not in zero_width))
            # collapse excessive whitespace (>=3 -> two spaces)
            txt = re.sub(r'\s{3,}', '  ', txt).strip()
            # collapse long repeated char runs (>8 -> 8)
            txt = re.sub(r'(.)\1{8,}', lambda m: m.group(1) * 8, txt)
            if max_len is None:
                try:
                    import config as _cfg  # local import to avoid cycles
                    ml = getattr(_cfg, 'MEMORY_MAX_DOC_LENGTH', _DEFAULT_MAX_LEN)
                except Exception:
                    ml = _DEFAULT_MAX_LEN
            else:
                ml = max_len
            if len(txt) > ml:
                txt = txt[:ml] + '…'
            return txt
        except Exception:
            return ''

__all__ = ['InputSanitizer']
