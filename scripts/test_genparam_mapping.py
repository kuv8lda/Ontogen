"""Quick test for generation param mapping (non-linear adjustments).

Does not load heavy models; constructs brain instances without full init where needed.
"""
import os, sys
proj_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if proj_root not in sys.path:
    sys.path.insert(0, proj_root)
core_path = os.path.abspath(os.path.join(proj_root, 'src', 'core'))
if core_path not in sys.path:
    sys.path.insert(0, core_path)

from src.core.genparam_utils import adjust_generation_params
from src.core.brain import Brain

# Create a dummy base params
base = {'max_new_tokens': 20, 'top_k': 30, 'top_p': 0.92, 'temperature': 0.2, 'repeat_penalty': 1.3}

states = [
    {'arousal': 0.1, 'curiosity': 0.2, 'valence': 0.5},
    {'arousal': 0.3, 'curiosity': 0.5, 'valence': 0.5},
    {'arousal': 0.6, 'curiosity': 0.8, 'valence': 0.2},
    {'arousal': 0.9, 'curiosity': 0.95, 'valence': 0.1},
]

print('Using Brain.adjust via adjust_generation_params')
for s in states:
    p = adjust_generation_params(base, s)
    print('state=', s, '\n params=', p, '\n')

# Also sanity check Brain.get_generation_params path
b = Brain(pretrained_path=None)
for s in states:
    print('Brain.get_generation_params for', s, '\n', b.get_generation_params(10, internal_state=s))
