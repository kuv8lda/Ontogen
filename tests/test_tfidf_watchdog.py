import os
import time
import importlib



def _set_flag(name: str, value: str):
    os.environ[name] = value
    # force reload config to pick new env
    if 'config' in importlib.sys.modules:
        del importlib.sys.modules['config']
    import config  # noqa: F401


def test_tfidf_watchdog_stall_detection(tmp_path):
    """Simulate a TF-IDF worker stall and ensure watchdog sets warning + rebuild flags.

    Strategy:
      - Enable background rebuild + watchdog via env flags.
      - Use very short hang / poll thresholds to speed up test (hang=0.3s poll=0.05s).
      - Create Memory and manually simulate: a rebuild was requested and in progress long ago.
      - Set _tfidf_last_progress_ts artificially in the past beyond hang threshold.
      - Wait until watchdog loop marks _tfidf_watchdog_warned True and re-asserts rebuild flags.
    Acceptance:
      - _tfidf_watchdog_warned becomes True within timeout.
      - _needs_tfidf_rebuild is True (watchdog 'nudged').
    """
    # Enable features (set env BEFORE importing Memory to avoid stale module-level config reference)
    _set_flag('ONT_MEMORY_TFIDF_ENABLED', '1')
    _set_flag('ONT_MEMORY_TFIDF_BACKGROUND_REBUILD', '1')
    _set_flag('ONT_MEMORY_TFIDF_WATCHDOG', '1')
    _set_flag('ONT_MEMORY_TFIDF_WATCHDOG_HANG_SEC', '0.3')
    _set_flag('ONT_MEMORY_TFIDF_WATCHDOG_POLL_SEC', '0.05')

    # Import after flags so that memory.py picks up fresh config
    from src.core.memory import Memory, TfidfVectorizer  # local import
    if TfidfVectorizer is None:  # pragma: no cover - environment without sklearn
        return
    m = Memory(path=str(tmp_path))

    # Simulate prior progress (build finished) and a stuck build in progress long ago
    m._tfidf_last_progress_ts = time.time() - 1.2  # > hang (0.3)
    m._tfidf_rebuild_flag = False
    m._tfidf_build_in_progress = True
    # Single deterministic watchdog iteration should detect stall
    detected = m._watchdog_single_check(hang=0.3)  # type: ignore[attr-defined]
    assert detected is True, 'Deterministic watchdog iteration failed to detect stall'
    # After detection, watchdog should keep rebuild nudged (either still in progress or flagged)
    # Watchdog should have nudged flags (may set rebuild_flag True even if we cleared it)
    # Watchdog should have nudged rebuild flag + needs flag
    assert getattr(m, '_tfidf_rebuild_flag', False) is True
    assert getattr(m, '_needs_tfidf_rebuild', False) is True

    # Now simulate progress recovery: update last progress time to now
    # Simulate progress recovery and ensure warned flag clears on next iteration
    m._tfidf_build_in_progress = False
    m._tfidf_last_progress_ts = time.time()
    _ = m._watchdog_single_check(hang=0.3)  # should clear warned
    assert getattr(m, '_tfidf_watchdog_warned', True) is False

    # Graceful shutdown to avoid stray background rebuild logs after test end
    try:
        m.close()  # type: ignore[attr-defined]
    except Exception:
        pass

