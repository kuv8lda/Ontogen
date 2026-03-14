"""Скрипт для удаления пустых воспоминаний."""
import sys
import os

# Add project root to path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)

from src.core.memory import Memory
from src.core.embedding_providers import HashEmbeddingProvider

def main():
    print("Инициализация памяти...")
    emb_provider = HashEmbeddingProvider(size=384)
    memory = Memory(embedding_provider=emb_provider)
    
    print("Поиск пустых/мусорных воспоминаний...\n")
    
    try:
        all_memories = memory.collection.get()
        total = len(all_memories['ids'])
        print(f"Всего воспоминаний: {total}")
        
        bad_ids = []
        for mem_id, text in zip(all_memories['ids'], all_memories['documents']):
            # Пустые
            if not text or len(text.strip()) == 0:
                bad_ids.append(mem_id)
            # JSON от llama-cpp (сырой вывод модели)
            elif text.startswith("{'id': 'cmpl-") or text.startswith('{"id": "cmpl-'):
                bad_ids.append(mem_id)
        
        print(f"Найдено пустых/мусорных воспоминаний: {len(bad_ids)}")
        
        if bad_ids:
            # Показываем примеры
            print("\nПримеры (первые 3):")
            count = 0
            for mem_id, text in zip(all_memories['ids'], all_memories['documents']):
                if mem_id in bad_ids and count < 3:
                    print(f"  - {text[:80]}...")
                    count += 1
            
            confirm = input(f"\nУдалить {len(bad_ids)} пустых/мусорных воспоминаний? (yes/no): ")
            if confirm.lower() == 'yes':
                memory.collection.delete(ids=bad_ids)
                print(f"\n✅ Удалено {len(bad_ids)} пустых/мусорных воспоминаний")
                print(f"Осталось: {total - len(bad_ids)} воспоминаний")
            else:
                print("\n❌ Отменено")
        else:
            print("✅ Пустых/мусорных воспоминаний не найдено")
    
    except Exception as e:
        print(f"Ошибка: {e}")

if __name__ == "__main__":
    main()
