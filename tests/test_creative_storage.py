"""Tests for Creative Output Storage (T-P4-047)."""
import pytest


def test_creation_storage(tmp_path):
    """Творческие создания сохраняются в отдельную коллекцию."""
    from src.core.memory import Memory
    
    mem = Memory(path=str(tmp_path / 'test_db'))
    
    creation_id = mem.store_creation(
        text="Я создал новую мелодию в голове",
        originality_score=0.85,
        style_signature="melodic_abstract"
    )
    
    assert creation_id
    assert mem.creations_count == 1


def test_creation_retrieval_isolation(tmp_path):
    """Творческие создания изолированы от основной памяти."""
    from src.core.memory import Memory
    
    mem = Memory(path=str(tmp_path / 'test_db'))
    
    # Добавляем в основную память
    mem.add_memory("Обычное воспоминание", {"type": "perception"})
    
    # Добавляем творческое создание
    mem.store_creation("Творческая мысль", originality_score=0.9)
    
    # Проверяем изоляцию
    regular_memories = mem.get_recent_memories(10)
    creations = mem.retrieve_creations(10)
    
    assert len(regular_memories) == 1
    assert len(creations) == 1
    assert regular_memories[0]['text'] != creations[0]['text']


def test_originality_metric(tmp_path):
    """Метрика оригинальности работает корректно."""
    from src.core.memory import Memory
    
    mem = Memory(path=str(tmp_path / 'test_db'))
    
    # Первое создание — максимальная оригинальность
    orig1 = mem.compute_originality("Совершенно новая идея")
    assert orig1 == 1.0
    
    # Сохраняем
    mem.store_creation("Совершенно новая идея", originality_score=orig1)
    
    # Похожий текст — низкая оригинальность
    orig2 = mem.compute_originality("Совершенно новая идея снова")
    assert orig2 < 0.5
    
    # Совсем другой текст — высокая оригинальность
    orig3 = mem.compute_originality("Абсолютно иная концепция")
    assert orig3 > 0.7
