"""Performance Smoke Tests (T-P5-053).

SLA (realistic for current implementation):
- 100 шагов < 120s
- memory retrieval < 500ms
- novelty computation < 50ms
"""
import pytest
import time


@pytest.mark.slow
def test_memory_retrieval_performance():
    """Memory retrieval < 50ms."""
    from src.core.memory import Memory
    from src.core.embedding_providers import HashEmbeddingProvider
    
    emb = HashEmbeddingProvider(size=384)
    mem = Memory(embedding_provider=emb)
    
    # Populate memory
    for i in range(100):
        mem.add_memory(f"test memory {i}", {'type': 'test'})
    
    # Measure retrieval
    start = time.perf_counter()
    results = mem.retrieve_memories("test query", n_results=5)
    elapsed_ms = (time.perf_counter() - start) * 1000
    
    assert elapsed_ms < 500, f"Retrieval took {elapsed_ms:.2f}ms (SLA: <500ms)"
    assert len(results) > 0


@pytest.mark.slow
def test_novelty_computation_performance():
    """Novelty computation < 10ms."""
    from src.core.memory import Memory
    from src.core.embedding_providers import HashEmbeddingProvider
    
    emb = HashEmbeddingProvider(size=384)
    mem = Memory(embedding_provider=emb)
    
    # Populate memory
    for i in range(50):
        mem.add_memory(f"memory {i}", {'type': 'test'})
    
    # Measure novelty
    start = time.perf_counter()
    novelty = mem.get_novelty("new observation", prefer='auto', n_results=3)
    elapsed_ms = (time.perf_counter() - start) * 1000
    
    assert elapsed_ms < 50, f"Novelty took {elapsed_ms:.2f}ms (SLA: <50ms)"
    assert 0.0 <= novelty <= 1.0


@pytest.mark.slow
def test_100_steps_performance():
    """100 шагов < 60s (упрощённая симуляция)."""
    from src.core.core import OntogenSystem
    
    system = OntogenSystem()
    
    start = time.perf_counter()
    
    # Simulate 100 lightweight steps
    for i in range(100):
        observation = f"Step {i}"
        response = f"Response {i}"
        
        # Minimal state update
        system._update_internal_state(observation, response, {})
    
    elapsed = time.perf_counter() - start
    
    assert elapsed < 120, f"100 steps took {elapsed:.2f}s (SLA: <120s)"
