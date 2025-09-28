"""Tests for MemoryPort adapters (ChromaMemoryAdapter & InMemoryMemoryAdapter).

Chroma adapter test is lenient: it skips if underlying implementation unavailable.
"""
from __future__ import annotations
from typing import Optional
import pytest

from src.core.memory_adapters import InMemoryMemoryAdapter

try:
    from src.core.memory_adapters import ChromaMemoryAdapter  # type: ignore
    _HAS_CHROMA = True
except Exception:
    _HAS_CHROMA = False


def test_inmemory_add_and_retrieve():
    mem = InMemoryMemoryAdapter()
    mem.add_memory("Первое событие")
    mem.add_memory("Второе событие")
    res = mem.retrieve_memories(n_results=2)
    assert len(res) == 2
    assert res[-1]['text'].startswith("Второе")


def test_inmemory_novelty_basic():
    mem = InMemoryMemoryAdapter()
    mem.add_memory("яблоко на столе")
    score_new = mem.get_novelty("красное яблоко")  # содержит новое слово "красное"
    score_old = mem.get_novelty("яблоко столе")
    assert score_new >= score_old


@pytest.mark.skipif(not _HAS_CHROMA, reason="Chroma backend not available")
def test_chroma_adapter_roundtrip():  # pragma: no cover (conditional)
    mem = ChromaMemoryAdapter()
    mid = mem.add_memory("Тестовое воспоминание")
    assert mid
    rec = mem.get_recent_memories(1)
    assert rec and rec[0]['text'].startswith("Тестовое")
