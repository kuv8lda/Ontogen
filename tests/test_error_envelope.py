"""Tests for ErrorEnvelope (T-P1-021)"""
from src.core.error_envelope import ErrorEnvelope, ErrorAggregator

def test_create_envelope():
    """Create envelope from exception"""
    try:
        raise ValueError("Test error message")
    except ValueError as e:
        envelope = ErrorEnvelope.create(
            event='test.error',
            error=e,
            transient=True
        )
    
    assert envelope.event == 'test.error'
    assert envelope.error_type == 'ValueError'
    assert envelope.transient is True
    assert envelope.message == "Test error message"
    assert len(envelope.details_hash) == 16

def test_identical_errors_same_hash():
    """Identical errors produce same hash"""
    try:
        raise RuntimeError("Same error")
    except RuntimeError as e1:
        env1 = ErrorEnvelope.create('test', e1)
    
    try:
        raise RuntimeError("Same error")
    except RuntimeError as e2:
        env2 = ErrorEnvelope.create('test', e2)
    
    assert env1.details_hash == env2.details_hash

def test_different_errors_different_hash():
    """Different errors produce different hashes"""
    try:
        raise ValueError("Error A")
    except ValueError as e1:
        env1 = ErrorEnvelope.create('test', e1)
    
    try:
        raise ValueError("Error B")
    except ValueError as e2:
        env2 = ErrorEnvelope.create('test', e2)
    
    assert env1.details_hash != env2.details_hash

def test_to_dict():
    """Convert envelope to dict"""
    try:
        raise ValueError("missing key")
    except ValueError as e:
        envelope = ErrorEnvelope.create('test', e, transient=False, extra='data')
    
    d = envelope.to_dict()
    assert d['error_type'] == 'ValueError'
    assert d['transient'] is False
    assert 'details_hash' in d
    assert d['message'] == "missing key"
    assert d['extra'] == 'data'

def test_aggregator_counts():
    """Aggregator counts identical errors"""
    agg = ErrorAggregator()
    
    try:
        raise ValueError("Repeated error")
    except ValueError as e:
        env1 = ErrorEnvelope.create('test', e)
        env2 = ErrorEnvelope.create('test', e)
        env3 = ErrorEnvelope.create('test', e)
    
    count1 = agg.record(env1)
    count2 = agg.record(env2)
    count3 = agg.record(env3)
    
    assert count1 == 1
    assert count2 == 2
    assert count3 == 3

def test_aggregator_summary():
    """Aggregator generates summary"""
    agg = ErrorAggregator()
    
    try:
        raise ValueError("Error A")
    except ValueError as e:
        env_a = ErrorEnvelope.create('event.a', e)
        agg.record(env_a)
        agg.record(env_a)
    
    try:
        raise RuntimeError("Error B")
    except RuntimeError as e:
        env_b = ErrorEnvelope.create('event.b', e, transient=True)
        agg.record(env_b)
    
    summary = agg.get_summary()
    
    assert len(summary) == 2
    assert summary[env_a.details_hash]['count'] == 2
    assert summary[env_a.details_hash]['event'] == 'event.a'
    assert summary[env_b.details_hash]['count'] == 1
    assert summary[env_b.details_hash]['transient'] is True

def test_aggregator_reset():
    """Aggregator reset clears state"""
    agg = ErrorAggregator()
    
    try:
        raise ValueError("Test")
    except ValueError as e:
        env = ErrorEnvelope.create('test', e)
        agg.record(env)
    
    assert len(agg.get_summary()) == 1
    
    agg.reset()
    
    assert len(agg.get_summary()) == 0

def test_long_message_truncation():
    """Long messages are truncated in hash"""
    long_msg = "x" * 200
    
    try:
        raise ValueError(long_msg)
    except ValueError as e:
        env = ErrorEnvelope.create('test', e)
    
    # Hash should be based on first 100 chars
    assert len(env.details_hash) == 16
    assert env.message == long_msg  # Full message preserved

def test_transient_flag():
    """Transient flag is preserved"""
    try:
        raise ConnectionError("Network timeout")
    except ConnectionError as e:
        env_transient = ErrorEnvelope.create('test', e, transient=True)
        env_permanent = ErrorEnvelope.create('test', e, transient=False)
    
    assert env_transient.transient is True
    assert env_permanent.transient is False
