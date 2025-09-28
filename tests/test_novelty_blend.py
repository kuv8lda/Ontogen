import pytest
from src.core.memory import Memory

class DummyCollection:
    def __init__(self, docs):
        self.docs = docs
    def get(self):
        # emulate chromadb get()
        return {
            'documents': [d['text'] for d in self.docs],
            'metadatas': [d.get('metadata',{}) for d in self.docs],
            'ids': [d.get('id','') for d in self.docs],
        }

@pytest.fixture
def memory():
    # 3 разных текста, 1 похожий
    docs = [
        {'text': 'кот спит на диване', 'id': '1'},
        {'text': 'собака играет в саду', 'id': '2'},
        {'text': 'птица летит высоко', 'id': '3'},
        {'text': 'кот спит на диване', 'id': '4'},
    ]
    mem = Memory()
    mem.collection = DummyCollection(docs)
    mem._tfidf_vectorizer = None  # force rebuild
    mem._needs_tfidf_rebuild = True
    mem._semantic_model = None  # отключаем semantic для чистого tfidf
    mem._semantic_matrix = None
    mem._semantic_ids = []
    mem._needs_semantic_rebuild = False
    return mem

def test_tfidf_novelty_order(memory):
    # Запрос похожий на первый документ
    n1 = memory.get_novelty('кот спит на диване', prefer='tfidf')
    # Запрос совсем другой
    n2 = memory.get_novelty('машина едет по дороге', prefer='tfidf')
    assert n2 > n1, f"Новизна для нового текста должна быть выше: {n2} > {n1}"

def test_tfidf_novelty_range(memory):
    n = memory.get_novelty('кот спит на диване', prefer='tfidf')
    assert 0.0 <= n <= 1.0, f"Новизна должна быть в диапазоне [0,1], сейчас {n}"

def test_blend_fallback(memory):
    # Если semantic недоступен, должен использовать tfidf
    n = memory.get_novelty('птица летит высоко', prefer='auto')
    n_tfidf = memory.get_novelty('птица летит высоко', prefer='tfidf')
    assert abs(n - n_tfidf) < 1e-6, "Blend должен fallback на tfidf если semantic недоступен"
