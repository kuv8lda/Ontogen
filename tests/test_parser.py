import re
import pytest

# simple parser functions copied/adapted from project logic
PREFIX_RE = re.compile(r"Llama\.generate:\s*(\d+)\s*prefix[- ]?match", re.IGNORECASE)


def extract_prefix_count(line: str):
    m = PREFIX_RE.search(line)
    if not m:
        return None
    try:
        return int(m.group(1))
    except Exception:
        return None


def test_happy_path():
    line = "Llama.generate: 4 prefix-match (prefix "
    assert extract_prefix_count(line) == 4


def test_no_match():
    line = "Some other output"
    assert extract_prefix_count(line) is None


def test_edge_nonint():
    line = "Llama.generate: N prefix-match"
    assert extract_prefix_count(line) is None


if __name__ == '__main__':
    pytest.main([__file__])
