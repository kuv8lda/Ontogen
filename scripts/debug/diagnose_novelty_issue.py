#!/usr/bin/env python3
"""
Диагностика проблемы с TF-IDF vs семантическим анализом.
Проверяет настройки и количество документов в памяти.
"""

import sys
import os

# Добавляем путь к исходному коду
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def diagnose_novelty_issue():
    """Диагностика проблемы с novelty источниками"""
    
    print("=== ДИАГНОСТИКА NOVELTY: TF-IDF vs СЕМАНТИКА ===\n")
    
    try:
        import config
        from core.memory import Memory
        from core.embedding_providers import HashEmbeddingProvider
        
        # Проверяем настройки
        print("📋 НАСТРОЙКИ:")
        print(f"SEMANTIC_NOVELTY_ALPHA: {getattr(config, 'SEMANTIC_NOVELTY_ALPHA', 'НЕ ЗАДАН')}")
        print(f"SEMANTIC_NOVELTY_MIN_DOCS: {getattr(config, 'SEMANTIC_NOVELTY_MIN_DOCS', 'НЕ ЗАДАН')}")
        print(f"MEMORY_TFIDF_ENABLED: {getattr(config, 'MEMORY_TFIDF_ENABLED', 'НЕ ЗАДАН')}")
        
        # Проверяем память
        print(f"\n📂 СОСТОЯНИЕ ПАМЯТИ:")
        emb_provider = HashEmbeddingProvider(size=384)
        memory = Memory(embedding_provider=emb_provider)
        
        # Подсчитываем документы
        try:
            all_mem = memory.collection.get()
            ids_raw = all_mem.get('ids') or []
            if ids_raw and isinstance(ids_raw[0], list):
                ids_raw = ids_raw[0]
            total_docs = len(ids_raw)
            print(f"Всего документов в ChromaDB: {total_docs}")
            
            # Показываем первые несколько ID для понимания
            if total_docs > 0:
                print(f"Первые 3 ID: {ids_raw[:3]}")
                
        except Exception as e:
            print(f"❌ Ошибка при чтении памяти: {e}")
            total_docs = 0
        
        # Проверяем memory_count
        memory_count = getattr(memory, 'memory_count', 0)
        print(f"Счетчик памяти (memory_count): {memory_count}")
        
        # Проверяем доступность семантики
        print(f"\n🔍 ДОСТУПНОСТЬ МЕТОДОВ:")
        
        # Проверяем sentence-transformers
        try:
            from sentence_transformers import SentenceTransformer
            from sklearn.metrics.pairwise import cosine_similarity
            print("✅ sentence-transformers доступен")
            semantic_available = True
        except ImportError:
            print("❌ sentence-transformers НЕ установлен")
            semantic_available = False
        
        # Проверяем embedding provider
        provider_available = memory._embedding_provider is not None
        print(f"✅ EmbeddingProvider доступен: {provider_available}")
        
        # Логика решения в get_novelty
        print(f"\n🧠 ЛОГИКА ПРИНЯТИЯ РЕШЕНИЯ:")
        min_docs = getattr(config, 'SEMANTIC_NOVELTY_MIN_DOCS', 25)
        alpha = getattr(config, 'SEMANTIC_NOVELTY_ALPHA', 0.6)
        
        print(f"Документов в памяти: {total_docs}")
        print(f"Минимум для семантики: {min_docs}")
        print(f"Альфа (вес семантики): {alpha}")
        
        if total_docs < min_docs:
            print("❌ ПРОБЛЕМА: Недостаточно документов для семантического анализа!")
            print(f"   Нужно минимум {min_docs}, а есть только {total_docs}")
            print("   -> Поэтому используется только TF-IDF")
        else:
            print("✅ Достаточно документов для семантики")
            
        if not semantic_available and not provider_available:
            print("❌ ПРОБЛЕМА: Нет доступных семантических методов!")
            print("   -> sentence-transformers не установлен И EmbeddingProvider недоступен")
        
        # Тестируем novelty
        print(f"\n🧪 ТЕСТ NOVELTY:")
        test_text = "Тестовый текст для проверки новизны"
        
        try:
            novelty_score = memory.get_novelty(test_text, prefer='auto')
            print(f"Novelty (auto): {novelty_score}")
            
            # Пробуем разные режимы
            try:
                tfidf_score = memory.get_novelty(test_text, prefer='tfidf')
                print(f"Novelty (tfidf): {tfidf_score}")
            except Exception as e:
                print(f"Novelty (tfidf): ОШИБКА - {e}")
                
            try:
                semantic_score = memory.get_novelty(test_text, prefer='semantic')
                print(f"Novelty (semantic): {semantic_score}")
            except Exception as e:
                print(f"Novelty (semantic): ОШИБКА - {e}")
                
        except Exception as e:
            print(f"❌ Ошибка при тестировании novelty: {e}")
        
        # Рекомендации
        print(f"\n💡 РЕКОМЕНДАЦИИ:")
        if total_docs < min_docs:
            print(f"1. Уменьшить SEMANTIC_NOVELTY_MIN_DOCS с {min_docs} до {max(1, total_docs)}")
            print(f"   Установить: ONT_SEMANTIC_NOVELTY_MIN_DOCS={max(1, total_docs)}")
        
        if not semantic_available:
            print("2. Установить sentence-transformers: pip install sentence-transformers")
            print("   ИЛИ использовать только EmbeddingProvider (HashEmbeddingProvider уже есть)")
            
        print("3. Альтернативно - временно использовать prefer='tfidf' в core.py")
        
        return True
        
    except Exception as e:
        print(f"❌ ОШИБКА при диагностике: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("Запуск диагностики проблемы TF-IDF vs семантика...\n")
    
    success = diagnose_novelty_issue()
    
    print(f"\n=== РЕЗУЛЬТАТ ДИАГНОСТИКИ ===")
    if success:
        print("🔍 Диагностика завершена. Проверьте рекомендации выше.")
    else:
        print("❌ Диагностика не удалась.")