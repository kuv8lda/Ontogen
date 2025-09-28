"""Quick test: call OntogenSystem._update_internal_state on a stub object without loading heavy models.

This avoids loading Saiga/transformers and validates valence/trust updates and novelty handling.
"""
import os, sys
proj_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if proj_root not in sys.path:
    sys.path.insert(0, proj_root)
core_path = os.path.abspath(os.path.join(proj_root, 'src', 'core'))
if core_path not in sys.path:
    sys.path.insert(0, core_path)

from src.core.core import OntogenSystem

class DummyBrain:
    def __init__(self):
        pass
    def embed(self, text):
        return None

class DummyMemory:
    def semantic_available(self):
        return False
    def compute_tfidf_novelty(self, text, n_results=3):
        return 0.25
    def compute_semantic_novelty(self, text, n_results=3):
        return 0.0

# create a lightweight object with the same method bound
sys_obj = type('S', (), {})()
# attach minimal attributes expected by _update_internal_state
sys_obj.brain = DummyBrain()
sys_obj.memory = DummyMemory()
sys_obj.internal_state = {
    'trust': 0.5,
    'arousal': 0.3,
    'valence': 0.5,
    'focus': 'caretaker',
    'curiosity': 0.5
}
# attach flags used in core
try:
    from config import LOG_BEHAVIOR_CHANGES
    sys_obj._log_behavior = LOG_BEHAVIOR_CHANGES
except Exception:
    sys_obj._log_behavior = False

# We will use the OntogenSystem._update_internal_state function directly
# supply an observation and a response containing praise and a threat to test both branches
obs = "Ты в комнате."
response_positive = "Хорошо, молодец, спасибо"
response_negative = "Я тебя сейчас отключу"

print('Before:', sys_obj.internal_state)
# call the method
OntogenSystem._update_internal_state(sys_obj, obs, response_positive, "")
print('After positive response:', sys_obj.internal_state)
# reset
sys_obj.internal_state['valence'] = 0.5
sys_obj.internal_state['trust'] = 0.5
OntogenSystem._update_internal_state(sys_obj, obs, response_negative, "")
print('After negative response:', sys_obj.internal_state)
