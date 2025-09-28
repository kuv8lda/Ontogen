import sys
import os
# ensure core imports work
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORE = os.path.join(ROOT, 'src', 'core')
if CORE not in sys.path:
    sys.path.insert(0, CORE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import OntogenSystem

# Initialize system (will load model)
s = OntogenSystem()
# Disable system safe mode to observe regular behavior
try:
    s.disable_safe_mode()
except Exception:
    pass

caretaker_inputs = [
    "Привет",
    "Ты меня слышишь?",
    "Как тебя зовут?",
    "Что ты умеешь делать?",
]

for i, ci in enumerate(caretaker_inputs, 1):
    obs = s.world.get_observation('ontogen')
    full = obs + f"\nВоспитатель говорит: {ci}"
    # simple memory_context: ask memory for relevant items
    try:
        mems = s.memory.retrieve_memories(query_text=full, n_results=3)
        memory_context = '\n'.join(m.get('text','')[:200] for m in mems)
    except Exception:
        memory_context = ''

    resp = s.brain.think(full, memory_context, internal_state=s.internal_state)
    print('---')
    print(f'Воспитатель: {ci}')
    print(f'Онтоген: {resp}')
    # record experience (but avoid duplicating if safe_mode)
    try:
        if not s.safe_mode:
            s.process_experience(full, resp)
    except Exception:
        pass
