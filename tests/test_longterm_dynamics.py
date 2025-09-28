import unittest
import os, sys
ROOT = os.path.abspath(os.getcwd())
CORE_PATH = os.path.join(ROOT, 'src', 'core')
if CORE_PATH not in sys.path:
    sys.path.insert(0, CORE_PATH)

from src.core.core import OntogenSystem

class DummyBrain:
    def __init__(self):
        self.last_surprise = 0.0
        self.last_surprise_source = 'none'

class DummyMemory:
    def compute_tfidf_novelty(self, txt, n_results=3):
        return 0.1
    def semantic_available(self):
        return False
    def retrieve_memories(self, **kwargs):
        return []

class LongTermDynamicsTests(unittest.TestCase):
    def setUp(self):
        self.sys = OntogenSystem()
        self.sys.brain = DummyBrain()
        self.sys.memory = DummyMemory()

    def test_sustained_negative_stimuli(self):
        # run many steps of negative outcomes and check valence decreases but remains bounded
        before_trust = float(self.sys.internal_state.get('trust', 0.5))
        for i in range(20):
            self.sys._last_sentiment = -1.0
            self.sys.brain.last_surprise = 5.0
            self.sys._last_surprise = 5.0
            self.sys._update_internal_state(f'ошибка {i}', 'не получилось', {})
        after_trust = float(self.sys.internal_state.get('trust', 0.0))
        self.assertGreaterEqual(after_trust, 0.0)
        self.assertLess(after_trust, before_trust, 'Trust should decrease under sustained negative stimuli')

    def test_alternating_positive_negative(self):
        # alternate positive and negative signals and ensure mood remains stable (no runaway)
        for i in range(30):
            if i % 2 == 0:
                self.sys._last_sentiment = 1.0
                self.sys.brain.last_surprise = 0.0
                self.sys._last_surprise = 0.0
                resp = 'хорошо'
            else:
                self.sys._last_sentiment = -1.0
                self.sys.brain.last_surprise = 8.0
                self.sys._last_surprise = 8.0
                resp = 'не получилось'
            self.sys._update_internal_state(f'шаг {i}', resp, {})
        self.assertTrue(0.0 <= self.sys.internal_state['mood'] <= 1.0)
        self.assertTrue(0.0 <= self.sys.internal_state['arousal'] <= 1.0)

if __name__ == '__main__':
    unittest.main()
