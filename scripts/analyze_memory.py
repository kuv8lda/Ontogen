#!/usr/bin/env python3
"""
Диагностический скрипт для анализа структуры памяти Онтогена.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.core.memory import Memory

def analyze_memory_structure():
    """Анализирует структуру данных в памяти."""
    print("🔍 АНАЛИЗ СТРУКТУРЫ ПАМЯТИ ОНТОГЕНА")
    print("=" * 50)
    
    try:
        m = Memory()
        data = m.collection.get()
        
        print(f"📊 Всего записей: {len(data['ids'])}")
        print()
        
        # Анализируем каждую запись
        for i, (id_val, doc, meta) in enumerate(zip(data['ids'], data['documents'], data['metadatas'])):
            print(f"--- Запись {i+1}: ID={id_val[:8]}... ---")
            
            # Показываем документ
            if len(doc) > 100:
                print(f"📄 Документ: {doc[:100]}...")
            else:
                print(f"📄 Документ: {doc}")
            
            # Анализируем метаданные
            print(f"🏷️  Метаданные: {meta}")
            
            # Проверяем, есть ли стандартные поля
            if isinstance(meta, dict):
                print(f"   - Поля: {list(meta.keys())}")
                
                # Проверяем timestamp
                if 'timestamp' in meta:
                    print(f"   - Время: {meta['timestamp']}")
                
                # Проверяем speaker
                if 'speaker' in meta:
                    print(f"   - Говорящий: {meta['speaker']}")
                
                # Проверяем type
                if 'type' in meta:
                    print(f"   - Тип: {meta['type']}")
            
            print()
        
        # Проверяем консистентность структуры
        print("🔍 АНАЛИЗ КОНСИСТЕНТНОСТИ:")
        meta_keys_sets = []
        for meta in data['metadatas']:
            if isinstance(meta, dict):
                meta_keys_sets.append(set(meta.keys()))
        
        if meta_keys_sets:
            # Находим общие поля
            common_keys = set.intersection(*meta_keys_sets) if meta_keys_sets else set()
            all_keys = set.union(*meta_keys_sets) if meta_keys_sets else set()
            
            print(f"✅ Общие поля во всех записях: {sorted(common_keys)}")
            print(f"📋 Все используемые поля: {sorted(all_keys)}")
            
            # Проверяем различия
            unique_combinations = set()
            for keys_set in meta_keys_sets:
                unique_combinations.add(tuple(sorted(keys_set)))
            
            if len(unique_combinations) > 1:
                print(f"⚠️  ПРОБЛЕМА: Найдено {len(unique_combinations)} различных комбинаций полей:")
                for i, combo in enumerate(unique_combinations, 1):
                    print(f"   Вариант {i}: {combo}")
            else:
                print("✅ Все записи имеют одинаковую структуру полей")
        
    except Exception as e:
        print(f"❌ ОШИБКА: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    analyze_memory_structure()