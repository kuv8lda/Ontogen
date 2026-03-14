"""Скрипт для удаления конкретных токсичных воспоминаний."""
import sys
import os

# Add project root to path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)

from src.core.memory import Memory
from src.core.embedding_providers import HashEmbeddingProvider

# Токсичные ID (вручную проверенные)
TOXIC_IDS = [
    "e70a1248-0772-43fd-975b-c2214b925360",  # "Выберите ответ на следующие вопросы..." - галлюцинация вопросов
    "8a9519bc-4848-459e-a0bf-866639e624bd",  # "Вы уверены..." - путаница местоимений
    "1f6c80b7-297f-46c2-b1a2-c25975a83589",  # "другим персонажем из прошлого" - галлюцинация
    "3ab9cec0-d593-48e3-9874-878b4356f6a0",  # "с объект" - грамматическая ошибка
]

def main():
    print("Инициализация памяти...")
    emb_provider = HashEmbeddingProvider(size=384)
    memory = Memory(embedding_provider=emb_provider)
    
    print(f"\nТоксичных воспоминаний к удалению: {len(TOXIC_IDS)}")
    
    # Показываем что будем удалять
    try:
        all_memories = memory.collection.get()
        print("\nПредпросмотр удаляемых записей:")
        print("=" * 80)
        
        for mem_id, text in zip(all_memories['ids'], all_memories['documents']):
            if mem_id in TOXIC_IDS:
                print(f"\nID: {mem_id}")
                print(f"Текст: {text[:150]}...")
                print("-" * 80)
        
        confirm = input(f"\nУдалить {len(TOXIC_IDS)} токсичных воспоминаний? (yes/no): ")
        if confirm.lower() == 'yes':
            memory.collection.delete(ids=TOXIC_IDS)
            print(f"\n✅ Удалено {len(TOXIC_IDS)} токсичных воспоминаний")
            
            # Проверяем результат
            remaining = memory.collection.get()
            print(f"Осталось воспоминаний: {len(remaining['ids'])}")
        else:
            print("\n❌ Отменено")
    
    except Exception as e:
        print(f"Ошибка: {e}")

if __name__ == "__main__":
    main()
