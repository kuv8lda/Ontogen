"""Скрипт для просмотра всех воспоминаний из базы данных."""
import sys
import os

# Add project root to path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)

from src.core.memory import Memory
from src.core.embedding_providers import HashEmbeddingProvider

def main():
    # Создаём лог-файл
    log_file = os.path.join(project_root, 'logs', 'all_memories.log')
    os.makedirs(os.path.dirname(log_file), exist_ok=True)
    
    print("Инициализация памяти...")
    emb_provider = HashEmbeddingProvider(size=384)
    memory = Memory(embedding_provider=emb_provider)
    
    print("Загрузка воспоминаний...\n")
    
    try:
        all_memories = memory.collection.get()
        total = len(all_memories['ids'])
        print(f"Всего воспоминаний: {total}\n")
        print("=" * 80)
        
        with open(log_file, 'w', encoding='utf-8') as f:
            f.write(f"Всего воспоминаний: {total}\n\n")
            f.write("=" * 80 + "\n")
            
            for i, (mem_id, text, metadata) in enumerate(zip(
                all_memories['ids'], 
                all_memories['documents'],
                all_memories['metadatas']
            )):
                output = f"\n[{i+1}/{total}] ID: {mem_id}\n"
                output += f"Метаданные: {metadata}\n"
                output += f"Текст: {text}\n"
                output += "-" * 80 + "\n"
                
                print(output, end='')
                f.write(output)
        
        print(f"\n✅ Лог сохранён в: {log_file}")
    
    except Exception as e:
        print(f"Ошибка: {e}")

if __name__ == "__main__":
    main()
