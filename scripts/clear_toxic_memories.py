"""Скрипт для очистки токсичных воспоминаний из базы данных.

ЭТИКА: Мы не удаляем всю память, а только токсичные записи (галлюцинации).
Это как лечение, а не лоботомия.
"""
import sys
import os

# Add project root to path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)

from src.core.memory import Memory
from src.core.embedding_providers import HashEmbeddingProvider

def is_toxic_memory(text: str) -> bool:
    """Проверяет токсичность воспоминания."""
    if not text or len(text) < 10:
        return True
    
    # Проверка на путаницу местоимений
    if "Вы:" in text or "Ты:" in text:
        return True
    
    # Проверка на странные фразы
    toxic_phrases = [
        "Пушкин", "Latin", "chicken", "однажды вечером", 
        "Чем же занимается", "приятным и спокойным"
    ]
    if any(phrase in text for phrase in toxic_phrases):
        return True
    
    # Проверка длины
    if len(text) > 300:
        return True
    
    return False

def main():
    print("Инициализация памяти...")
    emb_provider = HashEmbeddingProvider(size=384)
    memory = Memory(embedding_provider=emb_provider)
    
    print("Сканирование воспоминаний...")
    
    # Получаем все воспоминания
    try:
        all_memories = memory.collection.get()
        total = len(all_memories['ids'])
        print(f"Всего воспоминаний: {total}")
        
        toxic_ids = []
        for i, (mem_id, text) in enumerate(zip(all_memories['ids'], all_memories['documents'])):
            if is_toxic_memory(text):
                toxic_ids.append(mem_id)
                print(f"[{i+1}/{total}] Токсичное: {text[:80]}...")
        
        print(f"\nНайдено токсичных воспоминаний: {len(toxic_ids)}")
        
        if toxic_ids:
            confirm = input(f"Удалить {len(toxic_ids)} токсичных воспоминаний? (yes/no): ")
            if confirm.lower() == 'yes':
                memory.collection.delete(ids=toxic_ids)
                print(f"✅ Удалено {len(toxic_ids)} токсичных воспоминаний")
                print(f"Осталось: {total - len(toxic_ids)} воспоминаний")
            else:
                print("Отменено")
        else:
            print("✅ Токсичных воспоминаний не найдено")
    
    except Exception as e:
        print(f"Ошибка: {e}")

if __name__ == "__main__":
    main()
