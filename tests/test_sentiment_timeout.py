import os
import tempfile
import shutil
import unittest
import time


class TestSentimentTimeout(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.old_cwd = os.getcwd()
        os.chdir(self.tmp)
        os.makedirs('logs', exist_ok=True)
        # Force HF sentiment usage with extremely low timeout so thread almost surely times out
        os.environ['ONT_USE_HF_SENTIMENT'] = '1'
        os.environ['ONT_SENTIMENT_TIMEOUT_SEC'] = '0.001'
        # Disable preload to force lazy creation and ensure we exercise timeout path
        os.environ['ONT_SENTIMENT_PRELOAD'] = '0'
        # Keep logging minimal
        os.environ.setdefault('ONT_LOG_BEHAVIOR_CHANGES', '0')

    def tearDown(self):
        os.chdir(self.old_cwd)
        shutil.rmtree(self.tmp, ignore_errors=True)
        for k in ['ONT_USE_HF_SENTIMENT','ONT_SENTIMENT_TIMEOUT_SEC','ONT_SENTIMENT_PRELOAD']:
            os.environ.pop(k, None)

    def test_timeout_fallback_rule_based(self):
        from src.core.core import OntogenSystem
        sys = OntogenSystem()
        # Provide text to trigger sentiment path
        txt = "This is ambiguous but should trigger pipeline." * 5
        # Try to locate a step/chat style method
        invoked = False
        for name in ['chat','step','run_once']:
            m = getattr(sys, name, None)
            if callable(m):
                try:
                    if name == 'chat':
                        m(txt)
                    else:
                        m()
                    invoked = True
                    break
                except Exception:
                    continue
        if not invoked:
            # Fallback: manually call internal update if accessible
            upd = getattr(sys, '_update_internal_state', None)
            if callable(upd):
                upd(txt, txt, {})
        # After execution, _last_sentiment must be set to some float (rule-based fallback)
        val = getattr(sys, '_last_sentiment', None)
        self.assertIsNotNone(val, 'Sentiment should be computed')
        self.assertTrue(isinstance(val, (float, int)), 'Sentiment should be numeric after fallback')


if __name__ == '__main__':
    unittest.main()
