import time
import tempfile
import shutil
import os
import config
from src.core.memory import Memory


def test_background_tfidf_rebuild():
    td = tempfile.mkdtemp(prefix='ontogen_test_bg_')
    old_flag = getattr(config, 'MEMORY_TFIDF_BACKGROUND_REBUILD', False)
    try:
        config.MEMORY_TFIDF_BACKGROUND_REBUILD = True
        m = Memory(collection_name='test_bg_rebuild', path=td)
        # add several memories to trigger rebuild
        for i in range(5):
            m.add_memory(f'bg rebuild sample {i}')
        # Immediately after adds, flag should be set and background thread started
        assert getattr(m, '_needs_tfidf_rebuild', False) is True
        # Wait for background rebuild to finish (timeout-safe)
        timeout = 8.0
        start = time.time()
        while getattr(m, '_needs_tfidf_rebuild', True) and (time.time() - start) < timeout:
            time.sleep(0.1)
        assert getattr(m, '_needs_tfidf_rebuild', True) is False, 'Background TF-IDF rebuild did not finish in time'
        assert getattr(m, '_tfidf_vectorizer', None) is not None
    finally:
        config.MEMORY_TFIDF_BACKGROUND_REBUILD = old_flag
        try:
            shutil.rmtree(td)
        except Exception:
            pass
