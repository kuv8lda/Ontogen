"""Integration test for Memory Resource Guard (T-P1-019)"""
import os
import pytest
from src.core.memory import Memory


def test_resource_guard_integration_small_matrix(capsys):
    """Проверка что для маленькой матрицы не логируется предупреждение"""
    mem = Memory('test_guard_small')
    
    # Добавляем несколько документов
    for i in range(5):
        mem.add_memory(f"Test document {i} with some unique content")
    
    # Принудительно запускаем rebuild
    mem._build_tfidf_index()
    
    # Проверяем что нет предупреждения о trim
    captured = capsys.readouterr()
    assert 'memory.tfidf.trim.suggest' not in captured.out
    
    mem.close()


def test_resource_guard_integration_threshold_config(capsys, monkeypatch):
    """Проверка что порог читается из config"""
    # Устанавливаем очень низкий порог через env
    monkeypatch.setenv('ONT_MEMORY_TFIDF_TRIM_THRESHOLD', '10')
    
    mem = Memory('test_guard_threshold')
    
    # Добавляем документы чтобы превысить порог
    for i in range(20):
        mem.add_memory(f"Document {i} with various words to build vocabulary")
    
    # Принудительно запускаем rebuild
    mem._build_tfidf_index()
    
    # Проверяем что есть предупреждение
    captured = capsys.readouterr()
    assert 'memory.tfidf.trim.suggest' in captured.out or 'MEMORY_TFIDF_MAX_DOCS' in captured.out
    
    mem.close()
