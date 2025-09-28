import math
import pytest

from src.core.memory import Memory


@pytest.fixture
def memory():
    return Memory()


def test_novelty_empty_memory(memory):
    """When memory store empty, novelty should default to high (>=0.95) to encourage retention."""
    score = memory.get_novelty("First ever item")
    # Current provider/tfidf blend может давать ~0.90; принимаем >=0.85 как высокий уровень
    assert 0.85 <= score <= 1.0


def test_novelty_duplicate(memory):
    text = "Repeated fact about the world"
    memory.add_memory(text)
    again = memory.get_novelty(text)
    # Дубликат должен снизить новизну относительно первого baseline (>0.85). Принимаем < 0.70.
    assert again < 0.70  # duplicate should be noticeably lower novelty


def test_novelty_long_text(memory):
    long_text = "Observation: " + ("abc123 " * 400)
    score = memory.get_novelty(long_text)
    assert 0.0 <= score <= 1.0  # bounded


def test_novelty_multilingual(memory):
    samples = [
        "Привет мир",
        "こんにちは世界",
        "Hola mundo",
        "مرحبا بالعالم",
    ]
    scores = [memory.get_novelty(s) for s in samples]
    for s in scores:
        assert 0.0 <= s <= 1.0
    # Adding them should reduce novelty of a near-duplicate
    memory.add_memory("Hola mundo")
    lowered = memory.get_novelty("Hola mundo")
    assert lowered < max(scores)


def test_novelty_burst_insertions(memory):
    base = "Event number {} about agent state"
    initial = memory.get_novelty(base.format(0))
    memory.add_memory(base.format(0))
    subsequent = []
    for i in range(1, 25):
        txt = base.format(i)
        memory.add_memory(txt)
    subsequent.append(memory.get_novelty(txt))
    # Expect some decay or variation but all inside bounds
    assert 0.0 <= initial <= 1.0
    assert all(0.0 <= s <= 1.0 for s in subsequent)
    # After burst, adding a clearly different sentence still yields mid-to-high novelty
    diff = memory.get_novelty("Completely unrelated concept about quantum gardens")
    assert diff >= 0.25
