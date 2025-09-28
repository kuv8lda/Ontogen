import os
import time
import importlib
import config as cfg
from src.core.memory import Memory, TfidfVectorizer


def _set_flag(name: str, value: str):
    os.environ[name] = value
    if 'config' in importlib.sys.modules:
        del importlib.sys.modules['config']
    import config  # noqa: F401


def test_tfidf_background_rebuild_flag_workflow(tmp_path):
    if TfidfVectorizer is None:
        # Skip gracefully if sklearn not installed
        return
    _set_flag('ONT_MEMORY_TFIDF_BACKGROUND_REBUILD', '1')
    _set_flag('ONT_MEMORY_TFIDF_ENABLED', '1')
    # Shorten cooldown & worker poll for test speed
    _set_flag('ONT_MEMORY_TFIDF_REBUILD_COOLDOWN_SEC', '0.1')
    _set_flag('ONT_MEMORY_TFIDF_WORKER_POLL_SEC', '0.05')
    # create fresh memory
    m = Memory(path=str(tmp_path))
    # Initially index not built
    assert m._needs_tfidf_rebuild is True
    # Add a few docs -> worker should pick up rebuild soon
    for i in range(5):
        m.add_memory(f"doc {i}", {"type": "perception", "speaker": "world"})
    # Trigger an explicit novelty call to allow possible sync build if empty
    _ = m.get_novelty("probe text", prefer='tfidf')
    # Wait for worker to clear needs flag (with small timeout)
    deadline = time.time() + 5.0
    cleared = False
    while time.time() < deadline:
        if not m._needs_tfidf_rebuild:
            cleared = True
            break
        time.sleep(0.05)
    assert cleared, "Background worker did not clear _needs_tfidf_rebuild flag in time"
    # Now add one more doc and ensure flag is set again (debounce request)
    m.add_memory("final doc", {"type": "perception", "speaker": "world"})
    assert m._needs_tfidf_rebuild is True
