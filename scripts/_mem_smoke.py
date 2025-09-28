# coding: utf-8
import sys
import pprint
sys.path.insert(0, '.')
sys.path.insert(0, 'src')
from core.memory import Memory

m = Memory(collection_name='test_mem_local', path='data/memory_db')
print('semantic available:', getattr(m, 'semantic_available', lambda: False)())

id1 = m.add_memory('Привет мир', {'type':'test'})
print('added id', id1)

res = m.retrieve_memories(query_text='Привет', n_results=2)
print('retrieve count', len(res))
pp = pprint.PrettyPrinter(indent=2)
pp.pprint(res[:2])

print('tfidf novelty:', m.compute_tfidf_novelty('Новый текст', n_results=2))
print('semantic novelty:', getattr(m, 'compute_semantic_novelty', lambda q,n: 0.0)('Новый текст', 2))