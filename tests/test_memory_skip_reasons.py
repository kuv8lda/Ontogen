"""Tests for skip reason counters in Memory.add_memory.

We validate incrementing of:
 - empty_after_sanitize
 - hash_duplicate
 - identical_last
 - low_novelty

Approach:
 1. empty_after_sanitize: pass non-string or string that sanitizes to empty (e.g. many zero-width + spaces)
 2. hash_duplicate: insert a text, then insert same text again (with hash window enabled via env)
 3. identical_last: disable hash window (set to 0) to force fallback identical_last path
 4. low_novelty: build a small TF-IDF index so that a near-duplicate falls below threshold.

We reload config between env tweaks.

Skip if chromadb / sklearn not installed.
"""
from __future__ import annotations
import importlib
import pytest
import os

pytestmark = pytest.mark.skipif(importlib.util.find_spec('chromadb') is None, reason='chromadb not installed')
try:
    import sklearn  # noqa: F401
except Exception:  # pragma: no cover
    sklearn = None  # type: ignore
pytestmark = pytest.mark.skipif(sklearn is None, reason='sklearn not installed')

from src.core.memory import Memory  # noqa: E402


def _fresh():
    return Memory()


def test_skip_empty_after_sanitize(monkeypatch):
    m = _fresh()
    before = m.get_skip_stats().get('empty_after_sanitize', 0)
    garbage = "\u200b\u200c   \u200d"  # zero-width + spaces -> sanitized empty
    m.add_memory(garbage)
    after = m.get_skip_stats().get('empty_after_sanitize', 0)
    assert after == before + 1


def test_skip_hash_duplicate(monkeypatch):
    # enable hash window
    monkeypatch.setenv('ONT_MEMORY_DEDUP_HASH_WINDOW', '32')
    import config as cfg
    importlib.reload(cfg)
    m = _fresh()
    base = "уникальный текст для хэша"
    m.add_memory(base)
    before = m.get_skip_stats().get('hash_duplicate', 0)
    m.add_memory(base)  # duplicate triggers hash_duplicate
    after = m.get_skip_stats().get('hash_duplicate', 0)
    assert after == before + 1


def test_skip_identical_last(monkeypatch):
    # disable hash window
    monkeypatch.setenv('ONT_MEMORY_DEDUP_HASH_WINDOW', '0')
    import config as cfg
    importlib.reload(cfg)
    m = _fresh()
    txt = "повторяющийся текст для last"
    m.add_memory(txt)
    before = m.get_skip_stats().get('identical_last', 0)
    m.add_memory(txt)  # identical_last path (since hash dedup disabled)
    after = m.get_skip_stats().get('identical_last', 0)
    assert after == before + 1


def test_skip_low_novelty(monkeypatch):
    # ensure TF-IDF enabled and low novelty threshold high enough to trigger
    monkeypatch.setenv('ONT_MEMORY_TFIDF_ENABLED', '1')
    monkeypatch.setenv('ONT_MEMORY_STORE_MIN_NOVELTY', '0.95')  # very high threshold causes skips
    import config as cfg
    importlib.reload(cfg)
    m = _fresh()
    # add base docs to build index
    m.add_memory("яблоко груша апельсин")
    m.add_memory("яблоко банан виноград")
    # candidate with many overlapping tokens -> low novelty
    before = m.get_skip_stats().get('low_novelty', 0)
    m.add_memory("яблоко груша банан")
    after = m.get_skip_stats().get('low_novelty', 0)
    assert after == before + 1


if __name__ == '__main__':  # pragma: no cover
    pytest.main([__file__])
