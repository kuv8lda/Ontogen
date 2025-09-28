"""Test TF-IDF rebuild cooldown behavior.

Goal: ensure repeated rebuild triggers within cooldown window do NOT cause multiple
actual rebuilds (thrash). We approximate by capturing timestamp attribute changes.

Strategy:
 1. Create fresh Memory; add enough docs to allow index build.
 2. Force first novelty call (prefer='tfidf') -> initial build (records _last_tfidf_rebuild_ts).
 3. Immediately perform several novelty calls with different texts inside a very short loop
    while monkeypatching env MEMORY_TFIDF_REBUILD_COOLDOWN_SEC to a large value (e.g. 5 seconds)
    then reloading config so Memory._build_tfidf_index respects it.
 4. Confirm that _last_tfidf_rebuild_ts hasn't changed more than once (allowing zero or one change
    depending on timing) — specifically, no second rebuild within the enforced cooldown.

We skip if sklearn/chromadb not installed.
"""
from __future__ import annotations
import importlib
import time
import pytest

pytestmark = pytest.mark.skipif(importlib.util.find_spec('chromadb') is None, reason='chromadb not installed')
try:
    import sklearn  # noqa: F401
except Exception:  # pragma: no cover
    sklearn = None  # type: ignore
pytestmark = pytest.mark.skipif(sklearn is None, reason='sklearn not installed')

from src.core.memory import Memory  # noqa: E402


def _mem():
    return Memory()


def test_tfidf_rebuild_cooldown(monkeypatch):
    # Set a relatively long cooldown (5s) so rapid consecutive calls should not rebuild twice
    monkeypatch.setenv('ONT_MEMORY_TFIDF_REBUILD_COOLDOWN_SEC', '5')
    import config as cfg
    importlib.reload(cfg)

    m = _mem()
    # Add several documents to exceed any minimal doc threshold
    for i in range(6):
        m.add_memory(f"doc {i} alpha beta gamma {i}")
    # Initial build via novelty call
    n1 = m.get_novelty("probe text one", prefer='tfidf')
    assert 0.0 <= n1 <= 1.0
    first_ts = getattr(m, '_last_tfidf_rebuild_ts', 0.0)
    assert first_ts > 0.0, "Initial TF-IDF rebuild did not set timestamp"

    # Rapid subsequent calls that would normally request rebuild flag because we add more docs
    # Add more docs but stay within cooldown window
    for j in range(3):
        m.add_memory(f"extra {j} delta epsilon")
        _ = m.get_novelty("probe text two", prefer='tfidf')
        time.sleep(0.05)

    second_ts = getattr(m, '_last_tfidf_rebuild_ts', 0.0)
    # Should not have changed (no second rebuild) because cooldown=5s and we only waited ~0.15s
    assert second_ts == first_ts, f"Cooldown violated: timestamp changed within cooldown window ({second_ts} != {first_ts})"


if __name__ == '__main__':  # pragma: no cover
    pytest.main([__file__])
