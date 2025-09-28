import os
import tempfile
import shutil
import pytest

from src.core.memory import Memory, TfidfVectorizer

@pytest.mark.skipif(TfidfVectorizer is None, reason='sklearn not available')
def test_tfidf_rebuild_basic(monkeypatch):
    # Use temp dir for chroma persistence to avoid polluting real DB
    tmpdir = tempfile.mkdtemp(prefix='ontogen_mem_test_')
    try:
        m = Memory(path=tmpdir)
        texts = ["hello world", "another phrase", "curiosity drives discovery", "novel input data"]
        for t in texts:
            m.add_memory(t)
        # Force build by calling novelty (auto triggers build if needed)
        score = m.compute_tfidf_novelty("brand new observation")
        # After a build we expect vectorizer and matrix not None (unless docs < min_docs)
        assert (m._tfidf_vectorizer is not None and m._tfidf_matrix is not None) or score >= 0.0
        # Score should be within [0,1]
        assert 0.0 <= score <= 1.0
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)
