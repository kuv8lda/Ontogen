"""
Тесты для интеграции семантической системы памяти.
Проверяет, что воспоминания используются для создания эмоционального контекста,
а не копируются буквально.
"""
import pytest
from src.core.semantic_memory import SemanticMemoryAnalyzer, MemoryInfluence


def test_semantic_analyzer_creates_influence():
    """Проверяет, что анализатор создаёт влияние из воспоминаний"""
    analyzer = SemanticMemoryAnalyzer()
    
    memories = [
        ("Воспитатель похвалил меня за любопытство", {"importance": 0.8}),
        ("Я исследовал новый предмет на столе", {"importance": 0.7})
    ]
    
    influence = analyzer.create_semantic_context(memories)
    
    assert isinstance(influence, MemoryInfluence)
    assert influence.emotional_tone > 0  # Позитивный тон от похвалы
    assert influence.curiosity_level > 0.5  # Высокое любопытство
    assert 'любопытство' in influence.themes or 'исследование' in influence.themes


def test_semantic_context_not_literal_copy():
    """Проверяет, что контекст не является буквальной копией воспоминаний"""
    analyzer = SemanticMemoryAnalyzer()
    
    memories = [
        ("Я почувствовал радость, когда воспитатель похвалил меня", {"importance": 0.9})
    ]
    
    influence = analyzer.create_semantic_context(memories)
    formatted = analyzer.format_memory_influence(influence)
    
    # Контекст НЕ должен содержать буквальную копию текста
    assert "Я почувствовал радость, когда воспитатель похвалил меня" not in formatted
    # Но должен содержать эмоциональное влияние
    assert len(formatted) > 0
    assert any(word in formatted.lower() for word in ['опыт', 'влияние', 'уверенность', 'восприятие'])


def test_emotional_tone_calculation():
    """Проверяет правильность вычисления эмоционального тона"""
    analyzer = SemanticMemoryAnalyzer()
    
    # Позитивные воспоминания
    positive_memories = [
        ("Радость от общения с воспитателем", {"importance": 0.8}),
        ("Удивление от нового открытия", {"importance": 0.7})
    ]
    
    pos_influence = analyzer.create_semantic_context(positive_memories)
    assert pos_influence.emotional_tone > 0.3
    
    # Негативные воспоминания
    negative_memories = [
        ("Грусть от ухода воспитателя", {"importance": 0.8}),
        ("Тревога от неизвестности", {"importance": 0.7})
    ]
    
    neg_influence = analyzer.create_semantic_context(negative_memories)
    assert neg_influence.emotional_tone < -0.3


def test_associations_extraction():
    """Проверяет извлечение ассоциаций из воспоминаний"""
    analyzer = SemanticMemoryAnalyzer()
    
    memories = [
        ("Воспитатель поддержал меня в исследовании", {"importance": 0.8}),
        ("Красота субъективна, каждый видит по-своему", {"importance": 0.7})
    ]
    
    influence = analyzer.create_semantic_context(memories)
    
    # Должны быть извлечены ассоциации
    assert len(influence.associations) > 0
    # Проверяем наличие ожидаемых ассоциаций
    associations_str = ' '.join(influence.associations)
    assert 'воспитатель' in associations_str.lower() or 'поддержка' in associations_str.lower()


def test_confidence_boost_from_experience():
    """Проверяет, что опыт повышает уверенность"""
    analyzer = SemanticMemoryAnalyzer()
    
    # Много релевантного опыта
    rich_memories = [
        ("Успешно взаимодействовал с предметом", {"importance": 0.9}),
        ("Понял принцип работы механизма", {"importance": 0.8}),
        ("Воспитатель подтвердил правильность понимания", {"importance": 0.9})
    ]
    
    influence = analyzer.create_semantic_context(rich_memories)
    assert influence.confidence_boost > 0.5


def test_empty_memories_safe_handling():
    """Проверяет безопасную обработку пустых воспоминаний"""
    analyzer = SemanticMemoryAnalyzer()
    
    influence = analyzer.create_semantic_context([])
    
    assert influence.emotional_tone == 0.0
    assert influence.confidence_boost == 0.0
    assert influence.curiosity_level == 0.5  # Базовый уровень
    assert len(influence.themes) == 0
    assert len(influence.associations) == 0
