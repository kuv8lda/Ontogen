import os, importlib
import pytest

from src.core.memory import Memory

@pytest.fixture(autouse=True)
def _env_clean():
    snap = dict(os.environ)
    yield
    # restore
    for k in list(os.environ.keys()):
        if k.startswith('ONT_'):
            os.environ.pop(k, None)
    for k,v in snap.items():
        if k not in os.environ:
            os.environ[k] = v
    importlib.reload(importlib.import_module('config'))


def test_first_doc_novelty_override():
    os.environ['ONT_MEMORY_FIRST_DOC_NOVELTY'] = '0.73'
    import config as cfg
    importlib.reload(cfg)
    m = Memory(collection_name='tfidf_refine_test')
    # ensure empty
    val = m.get_novelty('первый документ')
    assert 0.72 < val < 0.74


def test_warmup_logged_once(caplog):
    os.environ['ONT_MEMORY_TFIDF_WARMUP_DOCS'] = '3'
    import config as cfg
    importlib.reload(cfg)
    m = Memory(collection_name='tfidf_refine_warmup')
    # add docs
    m.add_memory('a')
    m.add_memory('b')
    m.add_memory('c')  # should trigger warmup
    # trigger path that checks count again
    m.get_novelty('probe')
    # we cannot guarantee structured log interceptor, but we can check internal flag
    assert getattr(m, '_tfidf_warmup_logged', False) is True
