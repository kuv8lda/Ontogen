import os, importlib, pytest

def test_first_doc_custom_novelty():
    os.environ['ONT_MEMORY_FIRST_DOC_NOVELTY'] = '0.73'
    # ensure tfidf enabled off to isolate path (optional)
    os.environ['ONT_MEMORY_TFIDF_ENABLED'] = '1'
    import config as cfg  # initial import may have old values
    importlib.reload(cfg)
    from src.core.memory import Memory
    mem = Memory(collection_name='test_first_doc_custom')
    mem.clear_memory()
    try:
        val = mem.get_novelty('custom first')
        assert abs(val - 0.73) < 1e-6
    finally:
        mem.clear_memory()

@pytest.mark.parametrize('bad_val', ['-1.5','2.4'])
def test_first_doc_out_of_range_clamped(bad_val):
    os.environ['ONT_MEMORY_FIRST_DOC_NOVELTY'] = bad_val
    import config as cfg
    importlib.reload(cfg)
    from src.core.memory import Memory
    mem = Memory(collection_name='test_first_doc_clamp')
    mem.clear_memory()
    try:
        v = mem.get_novelty('doc')
        # Out-of-range must clamp to 1.0 per implementation fallback
        assert v == pytest.approx(1.0, abs=1e-6)
    finally:
        mem.clear_memory()
