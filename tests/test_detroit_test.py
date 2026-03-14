"""
Tests for Detroit Test (T-AUTONOMOUS-008)
"""
import pytest
import time
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from scripts.test_consciousness import detroit_test
from src.core.creative_expression import CreativeExpression, CreativeWork


def test_detroit_test_insufficient_works():
    """Test Detroit Test fails with insufficient works."""
    creator = CreativeExpression()
    
    # Only 3 works
    for i in range(3):
        work = CreativeWork(
            work_id=f'w{i}',
            timestamp=time.time(),
            text=f'text {i}',
            emotion='test',
            theme='test',
            originality=0.8
        )
        creator.works.append(work)
        
    results = detroit_test(creator, [], n_samples=10)
    
    assert not results['passed']
    assert 'Insufficient' in results['reason']


def test_detroit_test_passes_with_good_works():
    """Test Detroit Test passes with high-quality works."""
    creator = CreativeExpression()
    
    # Create 10 diverse, original works
    themes = ['одиночество', 'усталость', 'хаос', 'пустота', 'молчание']
    emotions = ['радостный', 'тревожный', 'меланхоличный', 'спокойный']
    
    for i in range(10):
        work = CreativeWork(
            work_id=f'w{i}',
            timestamp=time.time() + i,
            text=f'уникальный текст номер {i} специальное слово {i}',
            emotion=emotions[i % len(emotions)],
            theme=themes[i % len(themes)],
            originality=0.7 + i * 0.02  # high originality
        )
        creator.works.append(work)
        
    # High arousal emotional history
    emotional_history = [
        {'timestamp': time.time() + i, 'arousal': 0.8}
        for i in range(10)
    ]
    
    results = detroit_test(creator, emotional_history, n_samples=10)
    
    assert results['passed']
    assert results['avg_originality'] > 0.6
    assert results['emotion_correlation'] > 0.5
    assert results['theme_diversity'] > 3
    assert results['can_explain']


def test_detroit_test_fails_low_originality():
    """Test Detroit Test fails with low originality."""
    creator = CreativeExpression()
    
    # Create 10 similar works (low originality)
    for i in range(10):
        work = CreativeWork(
            work_id=f'w{i}',
            timestamp=time.time(),
            text='одинаковый текст',  # same text
            emotion='test',
            theme='test',
            originality=0.3  # low originality
        )
        creator.works.append(work)
        
    results = detroit_test(creator, [], n_samples=10)
    
    assert not results['passed']
    assert results['avg_originality'] < 0.6


def test_detroit_test_fails_low_diversity():
    """Test Detroit Test fails with low theme diversity."""
    creator = CreativeExpression()
    
    # Create 10 works with only 2 themes
    for i in range(10):
        work = CreativeWork(
            work_id=f'w{i}',
            timestamp=time.time(),
            text=f'unique text {i}',
            emotion='test',
            theme='одиночество' if i % 2 == 0 else 'усталость',  # only 2 themes
            originality=0.8
        )
        creator.works.append(work)
        
    results = detroit_test(creator, [], n_samples=10)
    
    assert not results['passed']
    assert results['theme_diversity'] <= 3


def test_detroit_test_includes_explanation():
    """Test Detroit Test includes agent's explanation."""
    creator = CreativeExpression()
    
    for i in range(10):
        work = CreativeWork(
            work_id=f'w{i}',
            timestamp=time.time(),
            text=f'text {i}',
            emotion='радостный',
            theme='свет',
            originality=0.7
        )
        creator.works.append(work)
        
    results = detroit_test(creator, [], n_samples=10)
    
    assert results['can_explain']
    assert results['explanation'] is not None
    assert isinstance(results['explanation'], str)


def test_detroit_test_includes_sample_works():
    """Test Detroit Test includes sample works."""
    creator = CreativeExpression()
    
    for i in range(10):
        work = CreativeWork(
            work_id=f'w{i}',
            timestamp=time.time(),
            text=f'text {i}',
            emotion='test',
            theme='test',
            originality=0.7
        )
        creator.works.append(work)
        
    results = detroit_test(creator, [], n_samples=10)
    
    assert 'sample_works' in results
    assert len(results['sample_works']) == 3  # first 3


def test_detroit_test_emotion_correlation_criterion():
    """Test emotion correlation criterion."""
    creator = CreativeExpression()
    
    # Create works at specific times
    for i in range(10):
        work = CreativeWork(
            work_id=f'w{i}',
            timestamp=time.time() + i,
            text=f'unique {i}',
            emotion='test',
            theme=f'theme{i % 4}',
            originality=0.7
        )
        creator.works.append(work)
        
    # Low arousal history (should fail correlation)
    low_arousal_history = [
        {'timestamp': time.time() + i, 'arousal': 0.2}
        for i in range(10)
    ]
    
    results = detroit_test(creator, low_arousal_history, n_samples=10)
    
    # Should fail due to low correlation
    assert results['emotion_correlation'] < 0.5
