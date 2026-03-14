"""
Tests for Metacognition Module (T-AUTONOMOUS-004)
"""
import pytest
import time
from src.core.metacognition import Metacognition, ThoughtRecord, CognitivePattern


def test_record_thought():
    """Test thought recording."""
    meta = Metacognition()
    meta.record_thought("decision", "choose action A", 0.8)
    
    assert len(meta.thought_history) == 1
    assert meta.thought_history[0].thought_type == "decision"
    assert meta.thought_history[0].confidence == 0.8


def test_confidence_clamping():
    """Test confidence is clamped to 0..1."""
    meta = Metacognition()
    meta.record_thought("decision", "test", 1.5)
    assert meta.thought_history[0].confidence == 1.0
    
    meta.record_thought("decision", "test", -0.5)
    assert meta.thought_history[1].confidence == 0.0


def test_evaluate_outcome():
    """Test outcome evaluation."""
    meta = Metacognition()
    meta.record_thought("decision", "test", 0.7)
    
    assert meta.thought_history[0].outcome_quality is None
    meta.evaluate_outcome(0, 0.9)
    assert meta.thought_history[0].outcome_quality == 0.9


def test_confidence_trend_growing():
    """Test confidence trend detection - growing."""
    meta = Metacognition()
    
    # Low confidence first
    for i in range(5):
        meta.record_thought("decision", f"test{i}", 0.3)
        time.sleep(0.01)
    
    # High confidence later
    for i in range(5):
        meta.record_thought("decision", f"test{i}", 0.9)
        time.sleep(0.01)
    
    trend = meta.get_confidence_trend()
    assert trend > 0.3  # significant growth


def test_confidence_trend_declining():
    """Test confidence trend detection - declining."""
    meta = Metacognition()
    
    # High confidence first
    for i in range(5):
        meta.record_thought("decision", f"test{i}", 0.9)
        time.sleep(0.01)
    
    # Low confidence later
    for i in range(5):
        meta.record_thought("decision", f"test{i}", 0.3)
        time.sleep(0.01)
    
    trend = meta.get_confidence_trend()
    assert trend < -0.3  # significant decline


def test_decision_quality():
    """Test decision quality calculation."""
    meta = Metacognition()
    
    meta.record_thought("decision", "test1", 0.8)
    meta.record_thought("decision", "test2", 0.7)
    meta.record_thought("decision", "test3", 0.6)
    
    meta.evaluate_outcome(0, 0.9)
    meta.evaluate_outcome(1, 0.8)
    meta.evaluate_outcome(2, 0.7)
    
    quality = meta.get_decision_quality()
    assert 0.79 < quality < 0.81  # avg of 0.9, 0.8, 0.7


def test_decision_quality_no_evaluations():
    """Test decision quality with no evaluations returns neutral."""
    meta = Metacognition()
    meta.record_thought("decision", "test", 0.8)
    
    quality = meta.get_decision_quality()
    assert quality == 0.5  # neutral


def test_should_reflect_probabilistic():
    """Test reflection is probabilistic."""
    meta = Metacognition()
    
    # Add some thoughts
    for i in range(10):
        meta.record_thought("decision", f"test{i}", 0.5)
    
    # Run many times, should get mix of True/False
    results = [meta.should_reflect(base_probability=0.3) for _ in range(100)]
    
    true_count = sum(results)
    assert 10 < true_count < 60  # probabilistic, not deterministic


def test_should_reflect_boosted_by_low_quality():
    """Test reflection probability boosted by low decision quality."""
    meta = Metacognition()
    
    # Add decisions with poor outcomes
    for i in range(10):
        meta.record_thought("decision", f"test{i}", 0.5)
        meta.evaluate_outcome(i, 0.2)  # poor quality
    
    # Should reflect more often
    results = [meta.should_reflect(base_probability=0.1) for _ in range(100)]
    true_count = sum(results)
    
    assert true_count > 12  # boosted by low quality


def test_should_reflect_boosted_by_declining_confidence():
    """Test reflection probability boosted by declining confidence."""
    meta = Metacognition()
    
    # High confidence first
    for i in range(5):
        meta.record_thought("decision", f"test{i}", 0.9)
        time.sleep(0.01)
    
    # Low confidence later
    for i in range(5):
        meta.record_thought("decision", f"test{i}", 0.3)
        time.sleep(0.01)
    
    # Should reflect more often due to decline
    results = [meta.should_reflect(base_probability=0.1) for _ in range(100)]
    true_count = sum(results)
    
    assert true_count > 15  # boosted by decline


def test_discover_patterns():
    """Test pattern discovery."""
    meta = Metacognition()
    
    # Add different thought types
    for i in range(6):
        meta.record_thought("decision", f"test{i}", 0.7)
    for i in range(3):
        meta.record_thought("reflection", f"test{i}", 0.6)
    for i in range(1):
        meta.record_thought("question", f"test{i}", 0.5)
    
    patterns = meta.discover_patterns()
    
    assert len(patterns) == 3
    assert patterns[0].pattern_type == "decision"  # most frequent
    assert patterns[0].frequency == 0.6  # 6/10


def test_pattern_success_rate():
    """Test pattern success rate calculation."""
    meta = Metacognition()
    
    # Add decisions with outcomes
    for i in range(5):
        meta.record_thought("decision", f"test{i}", 0.7)
        meta.evaluate_outcome(i, 0.9)  # high success
    
    patterns = meta.discover_patterns()
    
    assert len(patterns) == 1
    assert patterns[0].success_rate == 0.9


def test_patterns_stored():
    """Test patterns are stored in metacognition."""
    meta = Metacognition()
    
    for i in range(3):
        meta.record_thought("decision", f"test{i}", 0.7)
    meta.discover_patterns()
    
    assert "decision" in meta.patterns
    assert meta.patterns["decision"].pattern_type == "decision"


def test_get_metacognitive_state():
    """Test metacognitive state retrieval."""
    meta = Metacognition()
    
    for i in range(5):
        meta.record_thought("decision", f"test{i}", 0.7)
        meta.evaluate_outcome(i, 0.8)
    
    state = meta.get_metacognitive_state()
    
    assert state['thought_count'] == 5
    assert 'confidence_trend' in state
    assert 'decision_quality' in state
    assert state['dominant_pattern'] == "decision"


def test_describe_thinking():
    """Test natural language thinking description."""
    meta = Metacognition()
    
    # High confidence, good decisions
    for i in range(5):
        meta.record_thought("decision", f"test{i}", 0.9)
        meta.evaluate_outcome(i, 0.9)
        time.sleep(0.01)
    
    desc = meta.describe_thinking()
    
    assert isinstance(desc, str)
    assert len(desc) > 0
    assert "decision" in desc.lower() or "решения" in desc


def test_cleanup_old_thoughts():
    """Test old thoughts are cleaned up."""
    meta = Metacognition(history_window=0.1)  # 100ms window
    
    meta.record_thought("decision", "test1", 0.7)
    time.sleep(0.15)
    meta.record_thought("decision", "test2", 0.8)
    
    recent = meta._get_recent_thoughts()
    assert len(recent) == 1  # only test2


def test_thought_age():
    """Test thought age calculation."""
    record = ThoughtRecord(
        timestamp=time.time() - 5.0,
        thought_type="decision",
        content="test",
        confidence=0.7
    )
    
    age = record.age_seconds()
    assert 4.9 < age < 5.1


def test_cognitive_load_calculation():
    """Test cognitive load scales with thought count."""
    meta = Metacognition()
    
    # Few thoughts = low load
    for i in range(3):
        meta.record_thought("decision", f"test{i}", 0.7)
    
    state1 = meta.get_metacognitive_state()
    load1 = state1['cognitive_load']
    
    # Many thoughts = high load
    for i in range(17):
        meta.record_thought("decision", f"test{i}", 0.7)
    
    state2 = meta.get_metacognitive_state()
    load2 = state2['cognitive_load']
    
    assert load2 > load1


def test_no_patterns_with_few_thoughts():
    """Test no patterns discovered with < 3 thoughts."""
    meta = Metacognition()
    
    meta.record_thought("decision", "test1", 0.7)
    meta.record_thought("decision", "test2", 0.8)
    
    patterns = meta.discover_patterns()
    assert len(patterns) == 0
