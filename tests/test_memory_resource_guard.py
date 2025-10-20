"""Tests for Memory Resource Guard Extension (T-P1-019)"""

import pytest
from src.core.memory_resource_guard import check_tfidf_matrix_size, emit_tfidf_trim_suggestion


def test_check_tfidf_matrix_size_none():
    """Тест с отсутствующей матрицей"""
    result = check_tfidf_matrix_size(None, [])
    assert result['exceeded'] is False
    assert result['product'] == 0


def test_check_tfidf_matrix_size_small():
    """Тест с маленькой матрицей (ниже порога)"""
    # Mock sparse matrix
    class MockMatrix:
        shape = (100, 500)  # 100 docs, 500 features = 50,000
    
    ids = list(range(100))
    result = check_tfidf_matrix_size(MockMatrix(), ids, threshold=1_000_000)
    
    assert result['exceeded'] is False
    assert result['docs'] == 100
    assert result['features'] == 500
    assert result['product'] == 50_000
    assert result['recommendation'] is None


def test_check_tfidf_matrix_size_large():
    """Тест с большой матрицей (выше порога)"""
    class MockMatrix:
        shape = (5000, 4000)  # 5000 docs, 4000 features = 20,000,000
    
    ids = list(range(5000))
    result = check_tfidf_matrix_size(MockMatrix(), ids, threshold=1_000_000)
    
    assert result['exceeded'] is True
    assert result['docs'] == 5000
    assert result['features'] == 4000
    assert result['product'] == 20_000_000
    assert result['recommendation'] is not None
    assert 'MEMORY_TFIDF_MAX_DOCS' in result['recommendation']
    assert 'MEMORY_TFIDF_MAX_FEATURES' in result['recommendation']


def test_emit_tfidf_trim_suggestion_no_matrix():
    """Тест emit без матрицы"""
    class MockMemory:
        _tfidf_matrix = None
        _tfidf_ids = []
    
    # Не должно падать
    emit_tfidf_trim_suggestion(MockMemory())


def test_emit_tfidf_trim_suggestion_small_matrix():
    """Тест emit с маленькой матрицей (не логирует)"""
    class MockMatrix:
        shape = (10, 100)
    
    class MockMemory:
        _tfidf_matrix = MockMatrix()
        _tfidf_ids = list(range(10))
    
    # Не должно падать, не должно логировать warning
    emit_tfidf_trim_suggestion(MockMemory())


def test_emit_tfidf_trim_suggestion_large_matrix(capsys):
    """Тест emit с большой матрицей (логирует warning)"""
    class MockMatrix:
        shape = (10000, 5000)  # 50,000,000 > 1,000,000
    
    class MockMemory:
        _tfidf_matrix = MockMatrix()
        _tfidf_ids = list(range(10000))
    
    emit_tfidf_trim_suggestion(MockMemory())
    
    # Проверяем структурированное логирование в stdout
    captured = capsys.readouterr()
    assert 'memory.tfidf.trim.suggest' in captured.out
    assert '10000' in captured.out  # docs count
    assert '5000' in captured.out   # features count
