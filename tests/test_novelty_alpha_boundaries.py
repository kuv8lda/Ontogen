import importlib
import os

from src.core.memory import Memory


def _reimport_config_with_alpha(val: str):
    os.environ['ONT_SEMANTIC_NOVELTY_ALPHA'] = val
    # Drop cached module so that validation logic re-runs (if executed at import)
    if 'config' in globals():
        pass
    if 'config' in list(importlib.sys.modules.keys()):
        del importlib.sys.modules['config']
    import config  # noqa: F401  # re-import


def test_alpha_clamped_low():
    _reimport_config_with_alpha('-0.5')
    from config import SEMANTIC_NOVELTY_ALPHA
    assert 0.0 <= SEMANTIC_NOVELTY_ALPHA <= 1.0


def test_alpha_clamped_high():
    _reimport_config_with_alpha('1.7')
    from config import SEMANTIC_NOVELTY_ALPHA
    assert 0.0 <= SEMANTIC_NOVELTY_ALPHA <= 1.0


def test_alpha_exact_zero_behaves_like_tfidf(monkeypatch):
    _reimport_config_with_alpha('0')
    m = Memory()
    # add some docs
    m.add_memory('кот видит мышь', {'type': 'perception', 'speaker': 'world'})
    m.add_memory('мышь убегает', {'type': 'perception', 'speaker': 'world'})
    # query similar to existing
    n1 = m.get_novelty('кот наблюдает мышь')
    # with alpha 0 semantic ignored; emulate by forcing semantic path to fail and requery
    n2 = m.get_novelty('кот наблюдает мышь', prefer='tfidf')
    assert abs(n1 - n2) < 1e-6


def test_alpha_exact_one_prefers_semantic(monkeypatch):
    _reimport_config_with_alpha('1')
    m = Memory()
    m.add_memory('кот видит мышь', {'type': 'perception', 'speaker': 'world'})
    m.add_memory('мышь убегает', {'type': 'perception', 'speaker': 'world'})
    # If semantic embeddings not available fallback to tfidf -> values equal
    n_sem = m.get_novelty('кот наблюдает мышь', prefer='semantic')
    n_auto = m.get_novelty('кот наблюдает мышь')
    # auto should equal semantic (or fallback) when alpha=1
    assert abs(n_sem - n_auto) < 1e-6
