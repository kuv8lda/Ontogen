"""Quick TF-IDF novelty smoke test.

Creates a Memory, clears it, adds memories and computes TF-IDF novelty for queries.
"""
import os, sys
proj_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if proj_root not in sys.path:
    sys.path.insert(0, proj_root)
core_path = os.path.abspath(os.path.join(proj_root, 'src', 'core'))
if core_path not in sys.path:
    sys.path.insert(0, core_path)

from src.core.memory import Memory

m = Memory(path=os.path.join(proj_root, 'data', 'memory_db', 'test_tfidf'))
# clear collection to start fresh
"""Quick TF-IDF novelty smoke test.

Creates a Memory, clears it, adds memories and computes TF-IDF novelty for queries.
"""
import os, sys
proj_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if proj_root not in sys.path:
    sys.path.insert(0, proj_root)
core_path = os.path.abspath(os.path.join(proj_root, 'src', 'core'))
if core_path not in sys.path:
    sys.path.insert(0, core_path)

from src.core.memory import Memory

m = Memory(path=os.path.join(proj_root, 'data', 'memory_db', 'test_tfidf'))
# clear collection to start fresh
try:
    m.clear_memory()
except Exception:
    pass

texts = [
    "В комнате стоит стол и кресло.",
    "На полу лежит ковёр и рядом растение.",
    "На столе лежит книга о природе." 
]
for t in texts:
    m.add_memory(t, {'speaker': 'tester'})

# compute novelty for a similar query
q_similar = "В комнате есть стол и кресло"
q_new = "Космический корабль парит над океаном"

nov_sim = m.compute_tfidf_novelty(q_similar, n_results=3)
nov_new = m.compute_tfidf_novelty(q_new, n_results=3)

print('TF-IDF novelty (similar):', nov_sim)
print('TF-IDF novelty (novel):', nov_new)

# show IDs
print('Stored ids:', len(m._tfidf_ids), 'needs_rebuild:', m._needs_tfidf_rebuild)
