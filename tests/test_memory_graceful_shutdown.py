import os
import tempfile
import shutil
import unittest
import time


class TestMemoryGracefulShutdown(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.old = os.getcwd()
        os.chdir(self.tmp)
        os.makedirs('data', exist_ok=True)
        # Point memory DB to temp dir
        os.environ['ONT_MEMORY_DB'] = os.path.join(self.tmp, 'data', 'memory_db')
        # Keep TF-IDF enabled but background rebuild off to simplify
        os.environ['ONT_MEMORY_TFIDF_ENABLED'] = '1'
        os.environ['ONT_MEMORY_TFIDF_BACKGROUND_REBUILD'] = '0'
        os.environ['ONT_MEMORY_TFIDF_EAGER_BUILD'] = '0'
        # Speed up close wait
        os.environ['ONT_MEMORY_CLOSE_WAIT_SEC'] = '0.5'

    def tearDown(self):
        os.chdir(self.old)
        shutil.rmtree(self.tmp, ignore_errors=True)
        for k in ['ONT_MEMORY_DB','ONT_MEMORY_TFIDF_ENABLED','ONT_MEMORY_TFIDF_BACKGROUND_REBUILD','ONT_MEMORY_TFIDF_EAGER_BUILD','ONT_MEMORY_CLOSE_WAIT_SEC']:
            os.environ.pop(k, None)

    def test_close_waits_for_in_progress_flag(self):
        from src.core.memory import Memory
        mem = Memory()
        # Simulate a build in progress + background thread list
        mem._tfidf_build_in_progress = True  # type: ignore[attr-defined]
        import threading
        blocker_released = {'v': False}
        def _fake_worker():
            time.sleep(0.2)
            blocker_released['v'] = True
            mem._tfidf_build_in_progress = False  # type: ignore[attr-defined]
        th = threading.Thread(target=_fake_worker, daemon=True)
        mem._bg_threads = [th]  # type: ignore[attr-defined]
        th.start()
        start = time.time()
        mem.close()
        elapsed = time.time() - start
        # Ensure we waited at least ~0.18s (close spin loop) but less than timeout cushion
        self.assertGreaterEqual(elapsed, 0.18, f"Close returned too early (elapsed={elapsed:.3f})")
        self.assertTrue(blocker_released['v'])
        # Background thread should be joined or finished
        self.assertFalse(th.is_alive())


if __name__ == '__main__':
    unittest.main()
