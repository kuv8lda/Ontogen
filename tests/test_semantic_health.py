"""Tests for Semantic Health Metric (T-P1-022)"""
import time
from src.core.semantic_health import emit_semantic_health

class MockMemory:
    """Minimal mock for testing"""
    def __init__(self):
        self._semantic_model = None
        self._semantic_fail_consecutive = 0
        self._semantic_recent_novelties = []

def test_emit_semantic_health_basic():
    """Basic health emission"""
    mem = MockMemory()
    mem._semantic_model = "mock_model"
    mem._semantic_fail_consecutive = 0
    mem._semantic_recent_novelties = [0.5, 0.6, 0.7]
    
    health = emit_semantic_health(mem, force=True)
    
    assert health is not None
    assert health['enabled'] is True
    assert health['fail_streak'] == 0
    assert health['avg_novelty_last_k'] == 0.6

def test_emit_semantic_health_disabled():
    """Health when semantic disabled"""
    mem = MockMemory()
    mem._semantic_model = None
    
    health = emit_semantic_health(mem, force=True)
    
    assert health is not None
    assert health['enabled'] is False

def test_emit_semantic_health_fail_streak():
    """Health with consecutive failures"""
    mem = MockMemory()
    mem._semantic_model = None
    mem._semantic_fail_consecutive = 3
    
    health = emit_semantic_health(mem, force=True)
    
    assert health is not None
    assert health['fail_streak'] == 3

def test_emit_semantic_health_interval():
    """Health respects interval"""
    mem = MockMemory()
    mem._semantic_model = "mock"
    
    # First emission
    health1 = emit_semantic_health(mem, force=True)
    assert health1 is not None
    
    # Immediate second (within interval)
    health2 = emit_semantic_health(mem, force=False, interval_sec=1.0)
    assert health2 is None
    
    # After interval
    time.sleep(1.1)
    health3 = emit_semantic_health(mem, force=False, interval_sec=1.0)
    assert health3 is not None

def test_emit_semantic_health_no_novelties():
    """Health when no recent novelties"""
    mem = MockMemory()
    mem._semantic_model = "mock"
    mem._semantic_recent_novelties = []
    
    health = emit_semantic_health(mem, force=True)
    
    assert health is not None
    assert health['avg_novelty_last_k'] is None
