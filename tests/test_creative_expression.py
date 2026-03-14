"""
Tests for Creative Expression Module (T-AUTONOMOUS-007)
"""
import pytest
import time
from src.core.creative_expression import CreativeExpression, CreativeWork


def test_maybe_create_probabilistic():
    """Test creation is probabilistic."""
    creator = CreativeExpression()
    
    state = {
        'expression': 0.2,  # high need
        'curiosity': 0.8,
        'creative_drive': 0.7,
        'emotion': 'восторженный'
    }
    
    results = [creator.maybe_create(state, [], None) for _ in range(20)]
    created = [r for r in results if r is not None]
    
    # Should create some but not all (probabilistic)
    assert 5 < len(created) < 20


def test_create_from_state():
    """Test work creation from state."""
    creator = CreativeExpression()
    
    state = {
        'expression': 0.3,
        'emotion': 'тревожный',
        'needs': {'connection': 0.2, 'energy': 0.8}
    }
    
    work = creator._create_from_state(state, [], None)
    
    assert work is not None
    assert work.emotion == 'тревожный'
    assert work.theme == 'одиночество'  # from connection need
    assert 0 <= work.originality <= 1


def test_extract_symbols_rule_based():
    """Test symbol extraction from memory."""
    creator = CreativeExpression()
    
    memory = [
        {'text': 'солнце светит ярко солнце'},
        {'text': 'ветер дует сильно ветер'},
        {'text': 'облака плывут медленно'}
    ]
    
    symbols = creator._extract_symbols_rule_based(memory)
    
    assert len(symbols) <= 3
    assert 'солнце' in symbols or 'ветер' in symbols


def test_determine_theme_from_needs():
    """Test theme determination from needs."""
    creator = CreativeExpression()
    
    state = {'needs': {'energy': 0.1, 'connection': 0.8}}
    theme = creator._determine_theme(state)
    
    assert theme == 'усталость'  # energy is lowest


def test_synthesize_rule_based():
    """Test rule-based synthesis."""
    creator = CreativeExpression()
    
    text = creator._synthesize_rule_based(
        'меланхоличный',
        ['луна', 'ночь'],
        'одиночество'
    )
    
    assert isinstance(text, str)
    assert len(text) > 0
    assert 'меланхоличный' in text or 'одиночество' in text


def test_evaluate_originality_first_work():
    """Test first work is always original."""
    creator = CreativeExpression()
    
    originality = creator._evaluate_originality("test text")
    assert originality == 1.0


def test_evaluate_originality_decreases_with_similarity():
    """Test originality decreases with similar works."""
    creator = CreativeExpression()
    
    # Create first work
    work1 = CreativeWork(
        work_id='w1',
        timestamp=time.time(),
        text='солнце светит ярко',
        emotion='радостный',
        theme='свет',
        originality=1.0
    )
    creator.works.append(work1)
    
    # Similar text should have lower originality
    originality = creator._evaluate_originality('солнце светит ярко')
    assert originality < 0.5


def test_all_works_saved():
    """Test all works are saved regardless of originality."""
    creator = CreativeExpression()
    
    state = {
        'expression': 0.1,
        'curiosity': 0.9,
        'creative_drive': 0.9,
        'emotion': 'спокойный',
        'needs': {'meaning': 0.5}
    }
    
    # Force creation multiple times
    for _ in range(5):
        work = creator._create_from_state(state, [], None)
        
    assert len(creator.works) == 5


def test_identify_need_source():
    """Test need source identification."""
    creator = CreativeExpression()
    
    state = {'needs': {'energy': 0.2, 'connection': 0.8}}
    source = creator._identify_need_source(state)
    
    assert source == 'energy'  # lowest need


def test_get_recent_works():
    """Test getting recent works."""
    creator = CreativeExpression()
    
    for i in range(15):
        work = CreativeWork(
            work_id=f'w{i}',
            timestamp=time.time(),
            text=f'text {i}',
            emotion='test',
            theme='test',
            originality=0.5
        )
        creator.works.append(work)
        
    recent = creator.get_recent_works(10)
    assert len(recent) == 10
    assert recent[-1].work_id == 'w14'


def test_get_avg_originality():
    """Test average originality calculation."""
    creator = CreativeExpression()
    
    for i in range(5):
        work = CreativeWork(
            work_id=f'w{i}',
            timestamp=time.time(),
            text=f'text {i}',
            emotion='test',
            theme='test',
            originality=0.6 + i * 0.1
        )
        creator.works.append(work)
        
    avg = creator.get_avg_originality(5)
    assert 0.7 < avg < 0.9


def test_get_emotion_correlation():
    """Test emotion correlation calculation."""
    creator = CreativeExpression()
    
    # Create works
    for i in range(5):
        work = CreativeWork(
            work_id=f'w{i}',
            timestamp=time.time() + i,
            text=f'text {i}',
            emotion='test',
            theme='test',
            originality=0.5
        )
        creator.works.append(work)
        
    # Emotional history with high arousal
    history = [
        {'timestamp': time.time() + i, 'arousal': 0.8}
        for i in range(5)
    ]
    
    correlation = creator.get_emotion_correlation(history)
    assert correlation > 0.5


def test_get_theme_diversity():
    """Test theme diversity calculation."""
    creator = CreativeExpression()
    
    themes = ['одиночество', 'усталость', 'одиночество', 'хаос', 'пустота']
    for i, theme in enumerate(themes):
        work = CreativeWork(
            work_id=f'w{i}',
            timestamp=time.time(),
            text=f'text {i}',
            emotion='test',
            theme=theme,
            originality=0.5
        )
        creator.works.append(work)
        
    diversity = creator.get_theme_diversity(5)
    assert diversity == 4  # 4 unique themes


def test_can_explain_process():
    """Test explanation capability check."""
    creator = CreativeExpression()
    
    assert not creator.can_explain_process()
    
    work = CreativeWork(
        work_id='w1',
        timestamp=time.time(),
        text='test',
        emotion='test',
        theme='test',
        originality=0.5
    )
    creator.works.append(work)
    
    assert creator.can_explain_process()


def test_explain_process():
    """Test process explanation."""
    creator = CreativeExpression()
    
    for i in range(3):
        work = CreativeWork(
            work_id=f'w{i}',
            timestamp=time.time(),
            text=f'text {i}',
            emotion='радостный',
            theme='свет',
            originality=0.7
        )
        creator.works.append(work)
        
    explanation = creator.explain_process()
    
    assert isinstance(explanation, str)
    assert 'радостный' in explanation or 'свет' in explanation


def test_work_has_symbols():
    """Test work includes extracted symbols."""
    creator = CreativeExpression()
    
    memory = [
        {'text': 'звезда светит ночью звезда'}
    ]
    
    state = {
        'expression': 0.1,
        'emotion': 'спокойный',
        'needs': {'meaning': 0.5}
    }
    
    work = creator._create_from_state(state, memory, None)
    
    assert isinstance(work.symbols, list)


def test_work_counter_increments():
    """Test work counter increments."""
    creator = CreativeExpression()
    
    state = {
        'expression': 0.1,
        'emotion': 'test',
        'needs': {'meaning': 0.5}
    }
    
    work1 = creator._create_from_state(state, [], None)
    work2 = creator._create_from_state(state, [], None)
    
    assert work1.work_id != work2.work_id
    assert 'work_1' in work1.work_id
    assert 'work_2' in work2.work_id


def test_no_creation_with_low_probability():
    """Test no creation when probability is low."""
    creator = CreativeExpression()
    
    state = {
        'expression': 0.9,  # low need
        'curiosity': 0.1,
        'creative_drive': 0.1,
        'emotion': 'test'
    }
    
    results = [creator.maybe_create(state, [], None) for _ in range(20)]
    created = [r for r in results if r is not None]
    
    # Should create very few or none
    assert len(created) < 5


def test_originality_varies():
    """Test originality varies across works."""
    creator = CreativeExpression()
    
    state = {
        'expression': 0.1,
        'emotion': 'test',
        'needs': {'meaning': 0.5}
    }
    
    # Create multiple works
    for i in range(5):
        memory = [{'text': f'unique text {i} special word {i}'}]
        creator._create_from_state(state, memory, None)
        
    originalities = [w.originality for w in creator.works]
    
    # Should have variety (not all 1.0 or 0.0)
    assert len(set(originalities)) > 1
