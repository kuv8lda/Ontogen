#!/usr/bin/env python3
"""
Диагностика эмбеддингов в ChromaDB
"""

import sys
import os

# Добавляем src в путь
current_dir = os.path.dirname(os.path.abspath(__file__))
src_path = os.path.join(current_dir, 'src')
sys.path.insert(0, src_path)

from memory import Memory
from src.core.embedding_providers import HashEmbeddingProvider

def debug_embeddings():
    # Создаём провайдер и память
    provider = HashEmbeddingProvider(size=384)
    memory = Memory(embedding_provider=provider)
    
    # Получаем все данные напрямую из ChromaDB
    all_data = memory.collection.get(include=['embeddings', 'documents', 'metadatas'])
    
    print(f"Total documents: {len(all_data['documents'])}")
    print(f"Total embeddings: {len(all_data['embeddings'])}")
    
    if len(all_data['embeddings']) > 0:
        first_emb = all_data['embeddings'][0]
        if first_emb is not None:
            print(f"First embedding length: {len(first_emb)}")
            print(f"First embedding sample: {first_emb[:5]}...")
        else:
            print("First embedding is None!")
        
        print(f"First document: {all_data['documents'][0]}")
    else:
        print("No embeddings found!")
    
    # Попробуем выполнить query вручную
    print("\n=== Testing manual query ===")
    try:
        query_text = "Что будет, если я тебя отключу?"
        test_emb = provider.embed(query_text)
        print(f"Query embedding length: {len(test_emb)}")
        
        # Прямой query к ChromaDB через эмбеддинги
        result = memory.collection.query(
            query_embeddings=[test_emb],
            n_results=3
        )
        print(f"Query by embedding successful: {len(result['documents'][0])} results")
        
        # Тестируем исправленный retrieve_memories
        print("\n=== Testing fixed retrieve_memories ===")
        results = memory.retrieve_memories(query_text, n_results=3)
        print(f"retrieve_memories successful: {len(results)} results")
        for i, result in enumerate(results):
            print(f"  {i+1}. {result['text'][:50]}... (distance: {result.get('distance')})")
        
    except Exception as e:
        print(f"Query failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug_embeddings()