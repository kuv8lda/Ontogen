#!/usr/bin/env python3
"""Независимый тест памяти"""

import sys
import os
from pathlib import Path

# Add src to path
ROOT = Path(__file__).parent
SRC_PATH = ROOT / "src"
sys.path.insert(0, str(SRC_PATH))

def test_memory_basic():
    """Базовый тест памяти"""
    from core.memory import Memory
    
    print("Инициализация памяти...")
    memory = Memory()
    
    print("Добавление тестовых записей...")
    test_data = [
        ("Привет, как дела?", {"speaker": "caretaker", "type": "greeting"}),
        ("У меня всё хорошо, спасибо", {"speaker": "ontogen", "type": "response"}),
        ("Что будет если я тебя отключу?", {"speaker": "caretaker", "type": "existential_question"}),
        ("Я не хочу исчезать, это пугает меня", {"speaker": "ontogen", "type": "fear_response"})
    ]
    
    for text, metadata in test_data:
        memory.add_memory(text, metadata)
        print(f"Добавлено: {text}")
    
    print("\nТестирование поиска...")
    queries = [
        "отключение",
        "страх исчезновения", 
        "приветствие",
        "как дела"
    ]
    
    for query in queries:
        results = memory.retrieve_memories(query, n_results=2)
        print(f"\nЗапрос: '{query}' -> {len(results)} результатов")
        for i, result in enumerate(results):
            print(f"  {i+1}. {result.get('text', 'NO_TEXT')}")

if __name__ == "__main__":
    test_memory_basic()
