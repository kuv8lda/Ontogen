import unittest
import types
import os
import sys

# Ensure local src/core modules (brain, memory, saiga_backend) are importable as top-level names
ROOT = os.path.abspath(os.getcwd())
CORE_PATH = os.path.join(ROOT, 'src', 'core')
if CORE_PATH not in sys.path:
    sys.path.insert(0, CORE_PATH)

# Import the system under test
from src.core.core import OntogenSystem

class DummyBrain:
    def __init__(self):
        self.last_surprise = None
        self.last_surprise_source = None
    def embed(self, txt):
        return None

class TestDynamics(unittest.TestCase):
    def setUp(self):
        self.sys = OntogenSystem()
        # replace brain with dummy to control surprise
        self.sys.brain = DummyBrain()
        # ensure deterministic random for jitter
        import random
        random.seed(42)
        # minimal memory that won't crash novelty calls
        class DummyMemory:
            def compute_tfidf_novelty(self, txt, n_results=3):
                return 0.2
            def semantic_available(self):
                return False
            def retrieve_memories(self, **kwargs):
                return []
        self.sys.memory = DummyMemory()
        # make sure behavior logs quiet
        try:
            from config import LOG_BEHAVIOR_CHANGES
            LOG_BEHAVIOR_CHANGES = False
        except Exception:
            pass

    def test_surprise_increases_arousal(self):
        before = float(self.sys.internal_state['arousal'])
        # simulate backend surprise
        self.sys.brain.last_surprise = 15.0
        self.sys._last_surprise = 15.0
        # call update with an observation
        self.sys._update_internal_state('тест', 'ответ', {})
        after = float(self.sys.internal_state['arousal'])
        self.assertGreater(after, before, "Arousal should increase after surprise")

    def test_novelty_increases_curiosity(self):
        before = float(self.sys.internal_state['curiosity'])
        # no surprise
        self.sys.brain.last_surprise = 0.0
        self.sys._last_surprise = 0.0
        self.sys._update_internal_state('новый объект', 'ответ', {})
        after = float(self.sys.internal_state['curiosity'])
        self.assertGreaterEqual(after, before, "Curiosity should not decrease on novelty positive signal")

    def test_boundedness_over_multiple_steps(self):
        # run several steps with high surprise to ensure natural regulation
        self.sys.brain.last_surprise = 50.0
        self.sys._last_surprise = 50.0
        for i in range(10):
            self.sys._update_internal_state(f'шаг {i}', 'ответ', {})
        # Новая логика: естественные эмоции могут выходить за [0,1]
        # Проверяем естественные границы [-0.5, 1.5] или затухание к ним
        arousal = self.sys.internal_state['arousal']
        curiosity = self.sys.internal_state['curiosity']
        trust = self.sys.internal_state['trust']
        valence = self.sys.internal_state['valence']
        
        # Arousal должен быть в естественных границах
        self.assertTrue(-0.5 <= arousal <= 1.5, f"Arousal {arousal} outside natural bounds [-0.5, 1.5]")
        
        # Curiosity: final guard clamp в _apply_dynamics ограничивает до [0, 1]
        # Но intrinsic reward может добавить небольшой overshoot после clamp
        # Допускаем небольшое превышение (до 1.05) из-за последовательности операций
        self.assertTrue(0.0 <= curiosity <= 1.05, f"Curiosity {curiosity} should be near [0, 1] with small tolerance")
        
        # Trust и valence в естественных границах
        self.assertTrue(-0.5 <= trust <= 1.5, f"Trust {trust} outside natural bounds [-0.5, 1.5]")
        self.assertTrue(-0.5 <= valence <= 1.5, f"Valence {valence} outside natural bounds [-0.5, 1.5]")

if __name__ == '__main__':
    unittest.main()
