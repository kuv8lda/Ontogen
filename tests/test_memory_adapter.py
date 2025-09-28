"""Tests for MemoryPort adapters (Phase 1).

Focus: behaviour parity wrapper + basic ephemeral adapter features.
"""
from __future__ import annotations
from src.core.memory_adapters import InMemoryMemoryAdapter


def test_inmemory_add_and_retrieve():
    mem = InMemoryMemoryAdapter()
    mem.add_memory("Яблоко красное")
    mem.add_memory("Стол деревянный")
    all_items = mem.retrieve_memories(n_results=5)
    assert len(all_items) == 2

    filt = mem.retrieve_memories(query_text="яблоко")
    assert len(filt) == 1
    assert "Яблоко" in filt[0]['text']


def test_inmemory_recent_and_novelty():
    mem = InMemoryMemoryAdapter()
    mem.add_memory("ааа")
    novelty = mem.get_novelty("ааа")
    # identical chars -> novelty near 0
    assert 0.0 <= novelty <= 1.0

    novelty2 = mem.get_novelty("bbb")
    assert novelty2 >= novelty

    recent = mem.get_recent_memories(n_results=1)
    assert len(recent) == 1

    mem.clear_memory()
    assert mem.retrieve_memories() == []
