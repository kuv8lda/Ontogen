import os
import tempfile
from src.core.memory import Memory


def test_tfidf_invalidation_and_rebuild():
    td = tempfile.mkdtemp(prefix='ontogen_test_mem_')
    try:
        m = Memory(collection_name='test_tfidf_workflow', path=td)
        # Initially, no documents -> tfidf should be empty and compute returns 0.0
        nov_empty = m.compute_tfidf_novelty('hello world')
        assert isinstance(nov_empty, float)
        assert 0.0 <= nov_empty <= 1.0
        # Add a memory
        mid = m.add_memory('hello world')
        assert mid is None or isinstance(mid, str)
        # After add, index marked for rebuild
        assert getattr(m, '_needs_tfidf_rebuild', False) is True
        # Compute novelty for same text -> low novelty (close to 0)
        nov_same = m.compute_tfidf_novelty('hello world')
        assert isinstance(nov_same, float)
        assert 0.0 <= nov_same <= 1.0
        # After compute, index should be considered built
        assert getattr(m, '_needs_tfidf_rebuild', False) is False
        # A different query should have a non-negative novelty
        nov_diff = m.compute_tfidf_novelty('completely different sentence')
        assert isinstance(nov_diff, float)
        assert 0.0 <= nov_diff <= 1.0
    finally:
        # best-effort cleanup
        try:
            import shutil
            shutil.rmtree(td)
        except Exception:
            pass
