import pytest

from src.core.brain import Brain


def test_get_embedding_basic():
    b = Brain()
    emb = b.get_embedding("Hello world")
    # emb should be a numpy array or sequence
    assert emb is not None
    try:
        import numpy as np
        assert isinstance(emb, (list, tuple)) or hasattr(emb, 'shape')
    except Exception:
        assert hasattr(emb, '__len__')
