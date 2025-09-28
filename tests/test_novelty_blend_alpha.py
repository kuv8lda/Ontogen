"""Test blended novelty = alpha * semantic + (1-alpha) * tfidf in Memory.get_novelty(auto).

We simulate both semantic and tfidf availability by:
 - Monkeypatching compute_semantic_novelty and compute_tfidf_novelty to return fixed values.
 - Setting SEMANTIC_NOVELTY_ALPHA via env.
 - Ensuring semantic path considered (min docs condition) by patching collection.get to return enough docs.

Then assert blended value matches formula within small epsilon.
"""
from __future__ import annotations
import importlib
import pytest

from types import SimpleNamespace

pytestmark = pytest.mark.skipif(importlib.util.find_spec('chromadb') is None, reason='chromadb not installed')

try:
    import sklearn  # noqa: F401
except Exception:  # pragma: no cover
    sklearn = None  # type: ignore
pytestmark = pytest.mark.skipif(sklearn is None, reason='sklearn not installed')

from src.core.memory import Memory  # noqa: E402


def test_novelty_blend_formula(monkeypatch):
    alpha = 0.65
    sem_val = 0.8
    tfidf_val = 0.3

    monkeypatch.setenv('ONT_SEMANTIC_NOVELTY_ALPHA', str(alpha))
    monkeypatch.setenv('ONT_SEMANTIC_NOVELTY_MIN_DOCS', '1')
    import config as cfg
    importlib.reload(cfg)

    m = Memory()

    # Patch collection.get to simulate docs
    fake_results = {
        'documents': [["a"],["b"],["c"]],
        'metadatas': [[{'timestamp': '2025-09-16T00:00:00'}]],
        'ids': [["1","2","3"]]
    }
    def _fake_get():
        return fake_results
    monkeypatch.setattr(m.collection, 'get', _fake_get, raising=True)

    # Force both paths by monkeypatching compute methods
    monkeypatch.setattr(m, 'compute_semantic_novelty', lambda *a, **k: sem_val, raising=True)
    monkeypatch.setattr(m, 'compute_tfidf_novelty', lambda *a, **k: tfidf_val, raising=True)

    blended = m.get_novelty("probe text", prefer='auto')
    expected = alpha * sem_val + (1 - alpha) * tfidf_val
    assert abs(blended - expected) < 1e-6, (blended, expected)


if __name__ == '__main__':  # pragma: no cover
    pytest.main([__file__])
