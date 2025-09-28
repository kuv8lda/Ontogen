#!/usr/bin/env python3
# memory_maintenance.py
import chromadb
from datetime import datetime, timedelta
import shutil
import os

# Безопасный режим по умолчанию: не удалять ничего без явного отключения DRY_RUN
DRY_RUN = True

from config import MEMORY_DB_PATH


def backup_memory_db(backup_root='./memory_backups'):
    src = os.path.abspath(MEMORY_DB_PATH)
    if not os.path.exists(src):
        print(f"No memory_db found at {src}, skipping backup.")
        return None
    os.makedirs(backup_root, exist_ok=True)
    dst = os.path.join(backup_root, f"memory_db_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
    try:
        shutil.copytree(src, dst)
        print(f"\U0001F4E6 Backup created: {dst}")
        return dst
    except Exception as e:
        print(f"Backup failed: {e}")
        return None


def clean_empty_memories():
    """Удаляет пустые и короткие воспоминания (с поддержкой dry-run)"""
    client = chromadb.PersistentClient(path=MEMORY_DB_PATH)
    collections = client.list_collections()
    
    for collection in collections:
        results = collection.get()
        to_delete = []
        
        for i, doc in enumerate(results.get('documents', [])):
            if not doc.strip() or len(doc.strip()) < 5:
                to_delete.append(results['ids'][i])
        
        if to_delete:
            if DRY_RUN:
                print(f"[DRY RUN] Would delete {len(to_delete)} empty/short docs from {collection.name}")
            else:
                collection.delete(ids=to_delete)
                print(f"🗑️ Удалено {len(to_delete)} пустых/коротких записей из {collection.name}")

def archive_old_memories(days_threshold=30):
    """Архивирует старые воспоминания"""
    client = chromadb.PersistentClient(path=MEMORY_DB_PATH)
    collections = client.list_collections()
    
    # Создаем архивную коллекцию если её нет
    try:
        archive_collection = client.get_collection("ontogen_archive")
    except:
        archive_collection = client.create_collection(
            name="ontogen_archive",
            metadata={"description": "Архив старых воспоминаний Онтогена"}
        )
    
    for collection in collections:
        if collection.name == "ontogen_archive":
            continue
            
        results = collection.get()
        to_archive = []
        
        for i, metadata in enumerate(results.get('metadatas', [])):
            timestamp_str = metadata.get('timestamp', '')
            if timestamp_str:
                try:
                    timestamp = datetime.fromisoformat(timestamp_str)
                    if datetime.now() - timestamp > timedelta(days=days_threshold):
                        to_archive.append({
                            'id': results['ids'][i],
                            'document': results['documents'][i],
                            'metadata': metadata
                        })
                except:
                    continue
        
        if to_archive:
            if DRY_RUN:
                print(f"[DRY RUN] Would archive {len(to_archive)} items from {collection.name} into ontogen_archive")
            else:
                # Переносим в архив
                archive_collection.add(
                    documents=[item['document'] for item in to_archive],
                    metadatas=[item['metadata'] for item in to_archive],
                    ids=[f"archived_{item['id']}" for item in to_archive]
                )
                # Удаляем из основной коллекции
                collection.delete(ids=[item['id'] for item in to_archive])
                print(f"📦 Архивировано {len(to_archive)} старых записей из {collection.name}")

def analyze_memory_health():
    """Анализирует здоровье памяти и выдает рекомендации"""
    client = chromadb.PersistentClient(path=MEMORY_DB_PATH)
    collections = client.list_collections()
    
    print("🧠 АНАЛИЗ ЗДОРОВЬЯ ПАМЯТИ ОНТОГЕНА")
    print("=" * 40)
    
    for collection in collections:
        results = collection.get()
        count = len(results['ids'])
        
        if count == 0:
            print(f"📭 Коллекция {collection.name} пуста")
            continue
            
        # Анализ качества
        empty_count = sum(1 for doc in results['documents'] if not doc.strip())
        short_count = sum(1 for doc in results['documents'] if len(doc.strip()) < 5)
        
        print(f"📊 {collection.name}: {count} записей")
        print(f"   ⚠️  Пустых: {empty_count}, Коротких: {short_count}")
        
        if empty_count > count * 0.1:  # Более 10% пустых
            print("   ❗ ВЫСОКИЙ УРОВЕНЬ ПУСТЫХ ЗАПИСЕЙ - требуется очистка!")
        
        if short_count > count * 0.2:  # Более 20% коротких
            print("   ❗ ВЫСОКИЙ УРОВЕНЬ КОРОТКИХ ЗАПИСЕЙ - требуется очистка!")

if __name__ == "__main__":
    print("🔧 ОБСЛУЖИВАНИЕ ПАМЯТИ ОНТОГЕНА")
    print("=" * 40)

    # Создаём резервную копию перед изменениями
    backup_memory_db()

    analyze_memory_health()
    clean_empty_memories()
    archive_old_memories(30)

    print("\n✅ Обслуживание завершено")
