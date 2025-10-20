#!/usr/bin/env python3
"""
Тест новой семантической системы памяти.
Проверяет, что память влияет на стиль ответа через семантический контекст,
а не копирует текст напрямую.
"""

import sys
import os

from src.core.semantic_memory import SemanticMemoryAnalyzer, MemoryInfluence

def test_semantic_memory_analyzer():
    """Тест анализатора воспоминаний"""
    print("=== ТЕСТ СЕМАНТИЧЕСКОГО АНАЛИЗАТОРА ПАМЯТИ ===\n")
    
    # Создаем анализатор
    analyzer = SemanticMemoryAnalyzer()
    
    # Тестовые воспоминания
    test_memories = [
        ("Я почувствовал радость, когда воспитатель похвалил мои ответы.", 
         {"type": "emotion", "speaker": "ontogen", "importance": "0.8"}),
        ("Воспитатель спросил: 'Что ты видишь вокруг себя?'", 
         {"type": "dialogue", "speaker": "caretaker", "importance": "0.5"}),
        ("Я исследовал комнату, изучая каждый предмет внимательно.", 
         {"type": "action", "speaker": "ontogen", "importance": "0.6"}),
        ("Красота существует в глазах смотрящего.", 
         {"type": "philosophical", "speaker": "ontogen", "importance": "0.7"}),
    ]
    
    # Создаем семантический контекст
    memory_influence = analyzer.create_semantic_context(test_memories)
    
    print("📊 РЕЗУЛЬТАТ АНАЛИЗА:")
    print(f"Эмоциональный тон: {memory_influence.emotional_tone:.2f} (-1=грусть, +1=радость)")
    print(f"Уровень уверенности: {memory_influence.confidence_boost:.2f}")
    print(f"Любопытство: {memory_influence.curiosity_level:.2f}")
    print(f"Темы: {memory_influence.associations}")
    print(f"Ассоциации: {memory_influence.associations}")
    print(f"Ключевые слова настроения: {memory_influence.mood_keywords}")
    
    # Форматируем для промпта
    context = analyzer.format_memory_influence(memory_influence)
    print(f"\n💭 СЕМАНТИЧЕСКИЙ КОНТЕКСТ ДЛЯ ПРОМПТА:")
    print(f"'{context}'\n")
    
    # Проверяем, что в контексте нет прямого текста воспоминаний
    contains_direct_text = any(
        memory_text[:50] in context 
        for memory_text, _ in test_memories
    )
    
    assert not contains_direct_text, "Контекст содержит прямой текст из воспоминаний!"
    print("✅ УСПЕХ: Контекст не содержит прямого текста - только семантическое влияние!")

def test_memory_influence_scenarios():
    """Тест различных сценариев влияния памяти"""
    print("\n=== ТЕСТ СЦЕНАРИЕВ ВЛИЯНИЯ ПАМЯТИ ===\n")
    
    analyzer = SemanticMemoryAnalyzer()
    
    scenarios = [
        {
            "name": "Позитивные воспоминания",
            "memories": [
                ("Я почувствовал радость, когда воспитатель похвалил мои ответы.", 
                 {"importance": "0.8"}),
                ("Это было очень интересное открытие!", 
                 {"importance": "0.7"}),
            ]
        },
        {
            "name": "Грустные воспоминания", 
            "memories": [
                ("Мне стало грустно, когда воспитатель ушел.", 
                 {"importance": "0.6"}),
                ("Я скучаю по общению.", 
                 {"importance": "0.5"}),
            ]
        },
        {
            "name": "Философские размышления",
            "memories": [
                ("Красота существует в глазах смотрящего.", 
                 {"importance": "0.7"}),
                ("Время течет неумолимо, каждый момент уникален.", 
                 {"importance": "0.8"}),
            ]
        }
    ]
    
    for scenario in scenarios:
        print(f"🎭 {scenario['name']}:")
        influence = analyzer.create_semantic_context(scenario['memories'])
        context = analyzer.format_memory_influence(influence)
        
        print(f"  Тон: {influence.emotional_tone:.2f}")
        print(f"  Контекст: '{context}'")
        print()

def test_no_memory_fallback():
    """Тест поведения при отсутствии воспоминаний"""
    print("=== ТЕСТ ОТСУТСТВИЯ ВОСПОМИНАНИЙ ===\n")
    
    analyzer = SemanticMemoryAnalyzer()
    influence = analyzer.create_semantic_context([])
    
    print(f"Эмоциональный тон: {influence.emotional_tone}")
    print(f"Уверенность: {influence.confidence_boost}")
    print(f"Любопытство: {influence.curiosity_level}")
    
    context = analyzer.format_memory_influence(influence)
    print(f"Контекст: '{context}'")
    
    # Проверяем нейтральные значения
    is_neutral = (
        influence.emotional_tone == 0.0 and
        influence.confidence_boost == 0.0 and
        influence.curiosity_level == 0.5 and
        len(influence.themes) == 0 and
        len(influence.associations) == 0 and
        context == ""
    )
    
    assert is_neutral, "Неправильные значения по умолчанию"
    print("✅ УСПЕХ: При отсутствии памяти возвращаются нейтральные значения")

def main():
    """Запуск всех тестов"""
    print("Тестирование новой семантической системы памяти\n")
    
    tests = [
        test_semantic_memory_analyzer,
        test_memory_influence_scenarios, 
        test_no_memory_fallback
    ]
    
    for test in tests:
        test()
    
    print("\n🎉 ВСЕ ТЕСТЫ ПРОШЛИ! Семантическая система памяти готова к интеграции.")

if __name__ == "__main__":
    main()
