"""Test semantic rebuild failure path and auto-disable logic.

We set MEMORY_SEMANTIC_MAX_FAILS=1 so a single failure triggers auto-disable warning path.
A failing SentenceTransformer stub raises on init causing _build_semantic_index to record failure.
Assertions:
 - _semantic_fail_consecutive == 1
 - _semantic_model is None and _semantic_matrix is None
 - _needs_semantic_rebuild is False (disabled after failure)
 - second compute call does not increase fail counter (build_attempted gate)

Skip if chromadb / sklearn absent.
"""
from __future__ import annotations
import importlib
import pytest

pytestmark = pytest.mark.skipif(importlib.util.find_spec('chromadb') is None, reason='chromadb not installed')
try:
    import sklearn  # noqa: F401
except Exception:  # pragma: no cover
    sklearn = None  # type: ignore
pytestmark = pytest.mark.skipif(sklearn is None, reason='sklearn not installed')

from src.core.memory import Memory  # noqa: E402
import src.core.memory as mem_mod  # noqa: E402


class FailingST:  # always raises on init and encode
    def __init__(self, *args, **kwargs):
        raise RuntimeError("fail load")
    def encode(self, *a, **k):  # pragma: no cover - not reached
        raise RuntimeError("encode fail")


def test_semantic_rebuild_failure(monkeypatch):
    # Configure single-fail auto-disable
    monkeypatch.setenv('ONT_MEMORY_SEMANTIC_MAX_FAILS', '1')
    # Lower min docs to 1 and cooldown to 0 for immediate attempt
    monkeypatch.setenv('ONT_SEMANTIC_NOVELTY_MIN_DOCS', '1')
    import config as cfg
    importlib.reload(cfg)

    # Patch SentenceTransformer reference inside module
    monkeypatch.setattr(mem_mod, 'SentenceTransformer', FailingST, raising=True)

    m = Memory()
    m.add_memory("первый документ для semantic пути")

    # Trigger semantic novelty (prefer semantic)
    val = m.get_novelty("проверка ошибки", prefer='semantic')
    assert 0.0 <= val <= 1.0  # failure path returns 0.0 but clamp safe

    assert getattr(m, '_semantic_fail_consecutive', 0) == 1, "Fail counter not incremented"
    assert m._semantic_model is None
    assert m._semantic_matrix is None
    assert m._needs_semantic_rebuild is False

    # Second call should NOT increase counter (build_attempted prevents retry)
    _ = m.get_novelty("повторный вызов", prefer='semantic')
    assert getattr(m, '_semantic_fail_consecutive', 0) == 1, "Counter changed on second call despite build_attempted gate"


if __name__ == '__main__':  # pragma: no cover
    pytest.main([__file__])
