import pytest

from src.core.memory import Memory, _sanitize_text


def test_memory_input_truncation(monkeypatch):
    # Assume default max length from config or internal constant
    long_text = "a" * 20000  # deliberately very long
    m = Memory()
    m.add_memory(long_text, {"type": "perception", "speaker": "world"})
    recents = m.get_recent_memories(1)
    assert recents, "Memory should contain one truncated entry"
    stored = recents[0]["text"]
    assert len(stored) < len(long_text), "Text should have been truncated"
    # ensure sanitizer preserves non-empty
    assert len(stored) > 0


def test_sanitize_zero_width_trim():
    garbage = "\u200b\u200c\u200d   test"  # zero width + spaces + word
    cleaned = _sanitize_text(garbage)
    assert "test" in cleaned
    assert "\u200b" not in cleaned and "\u200c" not in cleaned and "\u200d" not in cleaned
