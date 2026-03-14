#!/usr/bin/env python3
"""
Диагностика проблемы с нерелевантными ответами Онтогена
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def main():
    print("=== ДИАГНОСТИКА ПРОБЛЕМЫ С ОТВЕТАМИ ===\n")
    
    try:
        # Импортируем минимальные компоненты
        from core.memory import Memory
        from core.embedding_providers import HashEmbeddingProvider
        
        # Инициализируем память
        emb_provider = HashEmbeddingProvider(size=384)
        memory = Memory(embedding_provider=emb_provider)
        
        print(f"📊 Количество документов в памяти: {memory.get_memory_count()}")
        
        # Симулируем поиск памяти как в логах
        test_queries = [
            "Ты в безопасном и спокойном месте. Спокойное горное озеро.",
            "Ты в безопасном и спокойном месте. Уютная комната с камином."
        ]
        
        for i, query in enumerate(test_queries, 1):
            print(f"\n🔍 ТЕСТ {i}: {query}")
            
            # Поиск памяти (как в core.py)
            retrieved = memory.retrieve_memories(query, n_results=3)
            print(f"Найдено воспоминаний: {len(retrieved)}")
            
            for j, mem in enumerate(retrieved):
                text = mem.get('text', '').strip()
                # Обрезаем как в core.py (строка ~1943)
                truncated = text[:120] + ('...' if len(text) > 120 else '')
                print(f"  [{j+1}] {truncated}")
                
            print(f"\n💡 ПРОБЛЕМА: Онтоген может использовать эти тексты в ответе!")
            print(f"    Вместо анализа вопроса: 'Что ты видишь вокруг?'")
            print(f"    Он может взять фрагмент памяти: '{retrieved[0].get('text', '')[:50]}...'")
            
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()