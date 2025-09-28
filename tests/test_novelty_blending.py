import os
import types
import pytest

# We test Memory.get_novelty blending behavior without heavy deps.
# If sklearn missing, test is skipped automatically.

from src.core.memory import Memory, TfidfVectorizer, SentenceTransformer

@pytest.mark.skipif(TfidfVectorizer is None, reason="sklearn not available for TF-IDF path")
def test_novelty_auto_tfidf_only(monkeypatch):
    m = Memory(collection_name='test_novelty_auto')
    # Ensure semantic disabled
    monkeypatch.setattr('src.core.memory.SentenceTransformer', None)
    texts = ["кот спит на ковре", "собака играет в саду", "птица летит высоко"]
    for t in texts:
        mid = m.add_memory(t)
        assert mid != ''
    score = m.get_novelty("новый кот спит", prefer='auto')
    assert 0.0 <= score <= 1.0

@pytest.mark.skipif(TfidfVectorizer is None, reason="sklearn not available for TF-IDF path")
def test_novelty_prefer_tfidf(monkeypatch):
    m = Memory(collection_name='test_novelty_tfidf')
    # force semantic off
    monkeypatch.setattr('src.core.memory.SentenceTransformer', None)
    for t in ["яблоко красное", "груша зелёная", "вкусный сок"]:
        m.add_memory(t)
    score = m.get_novelty("красное яблоко", prefer='tfidf')
    assert 0.0 <= score <= 1.0

@pytest.mark.skipif(TfidfVectorizer is None, reason="sklearn not available for TF-IDF path")
def test_novelty_empty_memory():
    m = Memory(collection_name='test_novelty_empty')
    s = m.get_novelty("что-то новое", prefer='tfidf')
    # empty memory => novelty == 1.0 per contract
    assert pytest.approx(1.0, rel=1e-6) == s

@pytest.mark.skipif(TfidfVectorizer is None, reason="sklearn not available for TF-IDF path")
def test_novelty_alpha_out_of_range(monkeypatch):
    m = Memory(collection_name='test_novelty_alpha')
    # disable semantic
    monkeypatch.setattr('src.core.memory.SentenceTransformer', None)
    for t in ["раз два три", "четыре пять шесть", "семь восемь девять"]:
        m.add_memory(t)
    # alpha out of range -> should fallback to single score path (tfidf)
    monkeypatch.setenv('SEMANTIC_NOVELTY_ALPHA', '2.5')  # should be ignored (out of (0,1))
    s = m.get_novelty("раз два десять", prefer='auto')
    assert 0.0 <= s <= 1.0

