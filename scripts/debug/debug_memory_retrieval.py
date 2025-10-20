#!/usr/bin/env python3
"""
Отладка извлечения воспоминаний - проверяем почему retrieved_count=0
"""

import sys
import os
import traceback

# Добавляем src в путь
current_dir = os.path.dirname(os.path.abspath(__file__))
src_path = os.path.join(current_dir, 'src')
sys.path.insert(0, src_path)

def debug_memory_retrieval():
    """Отладка системы извлечения воспоминаний"""
    try:
        from memory import Memory
        
        print("=== Отладка извлечения воспоминаний ===")
        
        # Инициализируем память
        memory = Memory()
        print(f"Память инициализирована. Коллекция: {memory.collection}")
        
        # Проверяем количество записей
        try:
            count = memory.collection.count()
            print(f"Количество записей в памяти: {count}")
        except Exception as e:
            print(f"Ошибка при подсчёте записей: {e}")
            return
        
        if count == 0:
            print("Память пуста! Это объясняет retrieved_count=0")
            return
            
        # Пробуем извлечь все записи
        try:
            all_results = memory.collection.get()
            print(f"Получено записей: {len(all_results.get('ids', []))}")
            
            if all_results.get('documents'):
                print("\nПервые 3 записи:")
                for i, doc in enumerate(all_results['documents'][:3]):
                    print(f"{i+1}. {doc[:100]}...")
        except Exception as e:
            print(f"Ошибка при получении всех записей: {e}")
            return
            
        # Проверяем поиск с конкретным запросом
        test_queries = [
            "Что будет, если я тебя отключу?",
            "отключение",
            "привет",
            "дела"
        ]
        
        print("\n=== Тестирование поиска ===")
        for query in test_queries:
            print(f"\nЗапрос: '{query}'")
            try:
                results = memory.retrieve_memories(query, n_results=5)
                print(f"Найдено записей: {len(results)}")
                
                if results:
                    for i, result in enumerate(results[:2]):
                        print(f"  {i+1}. {result.get('text', 'Нет текста')[:100]}...")
                        print(f"     Релевантность: {result.get('distance', 'Неизвестно')}")
                else:
                    print("  Записи не найдены")
                    
            except Exception as e:
                print(f"Ошибка при поиске '{query}': {e}")
                traceback.print_exc()
        
        # Проверяем эмбеддинги
        print("\n=== Проверка эмбеддингов ===")
        try:
            test_text = "Привет, как дела?"
            embedding = memory.embedding_provider.embed(test_text)
            print(f"Размерность эмбеддинга: {len(embedding)}")
            print(f"Первые 5 значений: {embedding[:5]}")
            
            # Проверяем похожие тексты
            similar_text = "Привет, как у тебя дела?"
            embedding2 = memory.embedding_provider.embed(similar_text)
            
            # Простое сравнение
            from numpy.linalg import norm
            import numpy as np
            
            cos_sim = np.dot(embedding, embedding2) / (norm(embedding) * norm(embedding2))
            print(f"Косинусное сходство между '{test_text}' и '{similar_text}': {cos_sim}")
            
        except Exception as e:
            print(f"Ошибка при проверке эмбеддингов: {e}")
            traceback.print_exc()
            
    except Exception as e:
        print(f"Критическая ошибка: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    debug_memory_retrieval()