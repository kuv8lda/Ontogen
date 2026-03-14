"""Скрипт для очистки тестовых воспоминаний из базы данных."""
import sys
import os

# Add project root to path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)

from src.core.memory import Memory
from src.core.embedding_providers import HashEmbeddingProvider

def is_test_memory(text: str) -> bool:
    """Проверяет является ли воспоминание тестовым."""
    if not text:
        return False
    
    test_patterns = [
        "комнат",
    ]
    
    return any(pattern in text for pattern in test_patterns)

def main():
    print("Инициализация памяти...")
    emb_provider = HashEmbeddingProvider(size=384)
    memory = Memory(embedding_provider=emb_provider)
    
    print("Сканирование тестовых воспоминаний...\n")
    
    try:
        all_memories = memory.collection.get()
        total = len(all_memories['ids'])
        print(f"Всего воспоминаний: {total}")
        
        test_ids = []
        for mem_id, text in zip(all_memories['ids'], all_memories['documents']):
            if is_test_memory(text):
                test_ids.append(mem_id)
        
        print(f"Найдено тестовых воспоминаний: {len(test_ids)}")
        
        if test_ids:
            print(f"\nПредпросмотр (первые 10):")
            for i, (mem_id, text) in enumerate(zip(all_memories['ids'], all_memories['documents'])):
                if mem_id in test_ids[:10]:
                    print(f"  - {text[:60]}...")
            
            confirm = input(f"\nУдалить {len(test_ids)} тестовых воспоминаний? (yes/no): ")
            if confirm.lower() == 'yes':
                memory.collection.delete(ids=test_ids)
                print(f"\n✅ Удалено {len(test_ids)} тестовых воспоминаний")
                print(f"Осталось: {total - len(test_ids)} воспоминаний")
            else:
                print("\n❌ Отменено")
        else:
            print("✅ Тестовых воспоминаний не найдено")
    
    except Exception as e:
        print(f"Ошибка: {e}")

if __name__ == "__main__":
    main()
