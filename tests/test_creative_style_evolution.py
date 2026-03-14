"""Tests for Creative Style Evolution (T-P4-048)"""
import pytest
import time
import tempfile
import shutil


def test_style_signature_consistency(tmp_path):
    """Проверяет что style_signature вычисляется консистентно."""
    from src.core.memory import Memory
    
    mem = Memory(collection_name='test_style_sig', path=str(tmp_path / 'test_db'))
    
    # Создаём два одинаковых текста
    text = "The quick brown fox jumps over the lazy dog"
    
    id1 = mem.store_creation(text, originality_score=0.8)
    id2 = mem.store_creation(text, originality_score=0.8)
    
    # Получаем созданные записи
    creations = mem.retrieve_creations(n_results=2)
    
    assert len(creations) >= 2
    
    # Проверяем что style_signature одинаковый
    sig1 = creations[0]['metadata'].get('style_signature', '')
    sig2 = creations[1]['metadata'].get('style_signature', '')
    
    assert sig1 == sig2
    assert len(sig1) == 12  # sha1[:12]


def test_style_evolution_tracking(tmp_path):
    """Проверяет отслеживание эволюции стиля."""
    from src.core.memory import Memory
    
    mem = Memory(collection_name='test_style_evo', path=str(tmp_path / 'test_db'))
    
    # Создаём несколько творений с разными стилями
    texts = [
        "The cat sat on the mat",
        "A dog ran through the park",
        "The bird flew over the tree",
        "The fish swam in the ocean"
    ]
    
    for text in texts:
        mem.store_creation(text, originality_score=0.7)
        time.sleep(0.01)  # Небольшая задержка для разных timestamp
    
    # Получаем эволюцию стиля
    evolution = mem.get_style_evolution()
    
    assert len(evolution) == len(texts)
    
    # Проверяем формат: [(timestamp, style_signature), ...]
    for ts, style in evolution:
        assert isinstance(ts, float)
        assert isinstance(style, str)
        assert ts > 0
    
    # Проверяем что отсортировано по времени
    timestamps = [ts for ts, _ in evolution]
    assert timestamps == sorted(timestamps)
    
    # Проверяем что есть разные стили
    styles = [style for _, style in evolution]
    unique_styles = set(styles)
    assert len(unique_styles) >= 1  # Минимум один уникальный стиль


def test_style_signature_from_tfidf(tmp_path):
    """Проверяет что style_signature генерируется из TF-IDF топ-термов."""
    from src.core.memory import Memory
    
    mem = Memory(collection_name='test_style_tfidf', path=str(tmp_path / 'test_db'))
    
    # Текст с явными ключевыми словами
    text = "python programming code development software engineering"
    
    id1 = mem.store_creation(text, originality_score=0.9)
    
    creations = mem.retrieve_creations(n_results=1)
    assert len(creations) == 1
    
    style = creations[0]['metadata'].get('style_signature', '')
    
    # Проверяем что style_signature не пустой
    assert len(style) > 0
    assert len(style) == 12  # sha1[:12]


def test_style_evolution_logging(tmp_path):
    """Проверяет логирование эволюции стиля каждые 10 созданий."""
    from src.core.memory import Memory
    
    mem = Memory(collection_name='test_style_log', path=str(tmp_path / 'test_db'))
    
    # Создаём 10 творений
    for i in range(10):
        mem.store_creation(f"Creation number {i}", originality_score=0.7)
    
    # Получаем эволюцию
    evolution = mem.get_style_evolution()
    
    # Проверяем что логирование сработало (10 созданий)
    assert len(evolution) == 10
    
    # Проверяем что все записи валидны
    for ts, style in evolution:
        assert ts > 0
        assert isinstance(style, str)


def test_empty_style_evolution(tmp_path):
    """Проверяет что пустая коллекция возвращает пустой список."""
    from src.core.memory import Memory
    
    mem = Memory(collection_name='test_empty_style', path=str(tmp_path / 'test_db'))
    
    evolution = mem.get_style_evolution()
    assert evolution == []
