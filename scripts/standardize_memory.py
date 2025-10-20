#!/usr/bin/env python3
"""
Исправление структуры метаданных в ChromaDB для единообразия.
Добавляет отсутствующие поля в старые записи.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.core.memory import Memory
from src.core.config import Config


def standardize_metadata():
    """Стандартизирует метаданные во всех записях памяти."""
    print("🔧 Стандартизация структуры метаданных в ChromaDB...")
    
    try:
        config = Config()
        memory = Memory(config)
        
        # Получаем все записи
        collection = memory.collection
        all_records = collection.get(include=['documents', 'metadatas', 'ids'])
        
        if not all_records['ids']:
            print("📭 База памяти пуста")
            return
            
        print(f"📊 Найдено записей: {len(all_records['ids'])}")
        
        # Проверяем каждую запись
        records_to_update = []
        standard_fields = {
            'speaker', 'timestamp', 'emotional_context', 
            'trust_level', 'valence_level', 'importance_score'
        }
        
        for i, (record_id, metadata) in enumerate(zip(all_records['ids'], all_records['metadatas'])):
            current_fields = set(metadata.keys())
            missing_fields = standard_fields - current_fields
            
            if missing_fields:
                print(f"  📝 Запись {record_id}: отсутствуют поля {missing_fields}")
                
                # Добавляем недостающие поля с дефолтными значениями
                updated_metadata = metadata.copy()
                
                if 'emotional_context' in missing_fields:
                    updated_metadata['emotional_context'] = 'neutral'
                if 'trust_level' in missing_fields:
                    updated_metadata['trust_level'] = 0.5
                if 'valence_level' in missing_fields:
                    updated_metadata['valence_level'] = 0.0
                if 'importance_score' in missing_fields:
                    updated_metadata['importance_score'] = 0.5
                    
                records_to_update.append((record_id, updated_metadata))
        
        # Обновляем записи с недостающими полями
        if records_to_update:
            print(f"🔄 Обновляем {len(records_to_update)} записей...")
            
            for record_id, new_metadata in records_to_update:
                try:
                    collection.update(
                        ids=[record_id],
                        metadatas=[new_metadata]
                    )
                    print(f"  ✅ Обновлена запись {record_id}")
                except Exception as e:
                    print(f"  ❌ Ошибка при обновлении {record_id}: {e}")
            
            print("✅ Стандартизация завершена!")
        else:
            print("✅ Все записи уже имеют правильную структуру")
            
        # Проверяем результат
        print("\n📋 Проверка результата:")
        updated_records = collection.get(include=['metadatas'])
        
        field_stats = {}
        for metadata in updated_records['metadatas']:
            for field in metadata.keys():
                field_stats[field] = field_stats.get(field, 0) + 1
        
        print("📊 Статистика полей:")
        for field, count in sorted(field_stats.items()):
            print(f"  {field}: {count} записей")
            
    except Exception as e:
        print(f"❌ Ошибка при стандартизации: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    standardize_metadata()