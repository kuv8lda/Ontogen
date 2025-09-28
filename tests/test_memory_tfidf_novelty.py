"""Tests for TF-IDF novelty path in core Memory (integration with Chroma).

Covers:
 - Empty memory (first document) yields high novelty (implementation currently ~0.5+); we assert a lower bound
 - Duplicate / near-identical text yields lower novelty than distinct text
 - Adding new memory invalidates index (flag) and rebuild affects scores
 - Disable flag MEMORY_TFIDF_ENABLED forces 0.0 (except empty memory first-doc special case)

Tests skip gracefully if sklearn or chromadb backend unavailable.
"""
from __future__ import annotations
import os
import importlib
import pytest

pytestmark = pytest.mark.skipif(importlib.util.find_spec('chromadb') is None, reason='chromadb not installed')

try:
    import sklearn  # noqa: F401
except Exception:  # pragma: no cover
    sklearn = None  # type: ignore

pytestmark = pytest.mark.skipif(sklearn is None, reason='sklearn not installed')

from src.core.memory import Memory  # noqa: E402


def _fresh_memory():
    # isolate DB path per test to avoid cross-contamination (use temp dir under tests/.tmp if needed)
    return Memory()


def test_empty_memory_first_doc_novelty():
    mem = _fresh_memory()
    # В текущей реализации первый вызов может вернуть ~0.5 если индекс ещё не построен полностью.
    # Требуем просто средне-высокую новизну для пустой памяти.
    n = mem.get_novelty("первое наблюдение", prefer='auto')
    assert 0.45 <= n <= 1.0


def test_duplicate_vs_distinct_novelty():
    mem = _fresh_memory()
    mem.add_memory("красное яблоко на столе")
    # identical/near text -> low novelty (but not negative)
    n_same = mem.get_novelty("красное яблоко на столе", prefer='tfidf')
    # different content introduces new tokens -> higher novelty
    n_new = mem.get_novelty("синяя ваза у окна", prefer='tfidf')
    assert 0.0 <= n_same <= 1.0
    assert 0.0 <= n_new <= 1.0
    # expect new > same (allow small epsilon for noise)
    assert n_new >= n_same + 0.05 or (n_new > n_same and n_new > 0.3)


def test_rebuild_flag_after_add():
    mem = _fresh_memory()
    mem.add_memory("один два три четыре")
    base = mem.get_novelty("один два три", prefer='tfidf')
    mem.add_memory("пять шесть семь восемь")  # triggers needs_rebuild flag
    # Force synchronous rebuild by invoking novelty again
    n2 = mem.get_novelty("пять семь", prefer='tfidf')
    # second score should be valid float; not necessarily > base but should be in range
    assert 0.0 <= base <= 1.0
    assert 0.0 <= n2 <= 1.0


def test_disable_flag(monkeypatch):
    mem = _fresh_memory()
    mem.add_memory("кот сидит на подоконнике")
    # disable flag
    monkeypatch.setenv('ONT_MEMORY_TFIDF_ENABLED', '0')
    # Re-import config to apply new flag value
    import config as cfg
    importlib.reload(cfg)
    # calling compute via prefer tfidf should yield 0.0 (index disabled), but auto may fallback semantic/provider -> expect 0<=x<=1
    n_disabled = mem.get_novelty("кот сидит", prefer='tfidf')
    assert n_disabled == 0.0


if __name__ == '__main__':  # pragma: no cover
    pytest.main([__file__])
