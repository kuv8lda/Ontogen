#!/usr/bin/env python3
"""
Детальная отладка поиска ChromaDB - выясняем почему fallback к get()
"""

import sys
import os
import traceback

# Добавляем src в путь
current_dir = os.path.dirname(os.path.abspath(__file__))
src_path = os.path.join(current_dir, 'src')
sys.path.insert(0, src_path)

def debug_chromadb_query():
    """Отладка ChromaDB query API"""
    try:
        from memory import Memory
        
        print("=== Отладка ChromaDB Query API ===")
        
        # Инициализируем память
        memory = Memory()
        print(f"Память инициализирована")
        
        # Тестируем прямой query
        test_query = "Что будет, если я тебя отключу?"
        print(f"\nТестируем query API с запросом: '{test_query}'")
        
        try:
            # Пытаемся сделать query напрямую через ChromaDB
            print("Вызываем collection.query напрямую...")
            results = memory.collection.query(
                query_texts=[test_query], 
                n_results=5
            )
            print(f"Query API работает! Результаты: {len(results.get('documents', [[]])[0])}")
            
            # Проверяем что возвращается
            if results.get('documents') and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0][:3]):
                    distance = results.get('distances', [[]])[0][i] if results.get('distances') else None
                    print(f"  {i+1}. {doc[:50]}... (distance: {distance})")
            else:
                print("  Документы не найдены")
                
        except Exception as e:
            print(f"ОШИБКА в query API: {e}")
            print("Это объясняет fallback к get()")
            traceback.print_exc()
            
            # Пробуем get() - это то что делается в fallback
            print("\nПробуем fallback get()...")
            try:
                all_results = memory.collection.get()
                print(f"get() работает, возвращает {len(all_results.get('documents', []))} записей")
            except Exception as e2:
                print(f"Даже get() не работает: {e2}")
                
        # Проверяем состояние коллекции
        print("\n=== Диагностика коллекции ===")
        try:
            # Метаданные коллекции
            print(f"Коллекция: {memory.collection.name}")
            print(f"Количество документов: {memory.collection.count()}")
            
            # Пытаемся получить первые несколько записей
            sample = memory.collection.get(limit=3)
            print(f"Первые 3 записи (get):")
            for i, doc in enumerate(sample.get('documents', [])[:3]):
                print(f"  {i+1}. {doc[:50]}...")
                
            # Проверяем есть ли эмбеддинги
            if sample.get('embeddings'):
                embed_len = len(sample['embeddings'][0]) if sample['embeddings'] else 0
                print(f"Размерность эмбеддингов: {embed_len}")
            else:
                print("Эмбеддинги отсутствуют - это может быть причиной проблемы!")
                
        except Exception as e:
            print(f"Ошибка при диагностике коллекции: {e}")
            traceback.print_exc()
            
    except Exception as e:
        print(f"Критическая ошибка: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    debug_chromadb_query()