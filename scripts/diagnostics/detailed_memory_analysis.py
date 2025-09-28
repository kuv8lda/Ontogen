"""Detailed memory analysis (legacy diagnostics) migrated to structured logging.

NOTE: Embedded generated script (memory_maintenance.py) still uses prints; will be
consolidated & migrated under Task 34 (memory maintenance consolidation).
"""
import chromadb
import json
from collections import Counter
from datetime import datetime
import re
from src.core.logging_bootstrap import get_logger

_log = get_logger()

def analyze_memory_database():
    _log.info('diagnostics.memory_detailed.start', banner='ДЕТАЛЬНЫЙ АНАЛИЗ ПАМЯТИ ОНТОГЕНА')
    
    try:
        from config import MEMORY_DB_PATH
        client = chromadb.PersistentClient(path=MEMORY_DB_PATH)
        collections = client.list_collections()
        _log.info('diagnostics.memory_detailed.collections_found', count=len(collections))

        if not collections:
            _log.info('diagnostics.memory_detailed.no_collections')
            return

        total_memories = 0
        all_memories = []

        for collection in collections:
            _log.info('diagnostics.memory_detailed.collection.header', name=collection.name, metadata=collection.metadata)

            try:
                results = collection.get()
                count = len(results['ids'])
                total_memories += count
                _log.info('diagnostics.memory_detailed.collection.count', name=collection.name, count=count)

                if count > 0:
                    types = []
                    speakers = []
                    timestamps = []
                    importance_levels = []

                    for i in range(count):
                        doc = results['documents'][i]
                        metadata = results['metadatas'][i] if results['metadatas'] and i < len(results['metadatas']) else {}
                        mem_type = metadata.get('type', 'unknown')
                        speaker = metadata.get('speaker', 'unknown')
                        timestamp = metadata.get('timestamp', '')
                        importance = metadata.get('importance', '0.5')
                        types.append(mem_type)
                        speakers.append(speaker)
                        timestamps.append(timestamp)
                        importance_levels.append(float(importance))
                        all_memories.append({'text': doc,'metadata': metadata,'id': results['ids'][i]})

                    type_counter = Counter(types)
                    _log.info('diagnostics.memory_detailed.collection.types', name=collection.name, types=dict(type_counter))
                    speaker_counter = Counter(speakers)
                    _log.info('diagnostics.memory_detailed.collection.speakers', name=collection.name, speakers=dict(speaker_counter))
                    valid_timestamps = [ts for ts in timestamps if ts]
                    if valid_timestamps:
                        try:
                            times = [datetime.fromisoformat(ts) for ts in valid_timestamps]
                            oldest = min(times)
                            newest = max(times)
                            _log.info('diagnostics.memory_detailed.collection.time_range', name=collection.name, oldest=oldest.isoformat(), newest=newest.isoformat())
                        except Exception:
                            _log.warning('diagnostics.memory_detailed.collection.time_format_issue', name=collection.name)
                    if importance_levels:
                        avg_importance = sum(importance_levels) / len(importance_levels)
                        _log.info('diagnostics.memory_detailed.collection.avg_importance', name=collection.name, avg=avg_importance)
                    empty_count = sum(1 for doc in results['documents'] if not doc.strip())
                    short_count = sum(1 for doc in results['documents'] if len(doc.strip()) < 5)
                    if empty_count > 0:
                        _log.warning('diagnostics.memory_detailed.collection.empty_entries', name=collection.name, count=empty_count)
                    if short_count > 0:
                        _log.warning('diagnostics.memory_detailed.collection.short_entries', name=collection.name, count=short_count, threshold=5)
                    unique_texts = set()
                    duplicate_count = 0
                    for doc in results['documents']:
                        if doc in unique_texts:
                            duplicate_count += 1
                        else:
                            unique_texts.add(doc)
                    if duplicate_count > 0:
                        _log.warning('diagnostics.memory_detailed.collection.duplicates', name=collection.name, duplicates=duplicate_count)
            except Exception as e:
                _log.error('diagnostics.memory_detailed.collection.error', name=collection.name, error=str(e))

        _log.info('diagnostics.memory_detailed.overall.header')
        _log.info('diagnostics.memory_detailed.overall.total', total=total_memories)

        if all_memories:
            # Анализ содержания на предмет абстрактных образов
            abstract_patterns = ['олобкаро', 'лу', 'колобок', 'сказк', 'абстрактн']
            abstract_count = 0
            
            for memory in all_memories:
                text = memory['text'].lower()
                if any(pattern in text for pattern in abstract_patterns):
                    abstract_count += 1
                    _log.warning('diagnostics.memory_detailed.abstract_memory', preview=memory['text'][:120])
            
            if abstract_count > 0:
                _log.warning('diagnostics.memory_detailed.abstract_total', count=abstract_count)
            
            # Анализ длины текста
            text_lengths = [len(mem['text']) for mem in all_memories]
            avg_length = sum(text_lengths) / len(text_lengths)
            _log.info('diagnostics.memory_detailed.avg_text_length', avg=avg_length)
            
            # Поиск очень длинных записей
            long_count = sum(1 for length in text_lengths if length > 200)
            if long_count > 0:
                _log.info('diagnostics.memory_detailed.long_entries', count=long_count, threshold=200)
        
    except Exception as e:
        _log.error('diagnostics.memory_detailed.connection_error', error=str(e))

def suggest_optimizations():
    _log.info('diagnostics.memory_detailed.optimizations.header')
    _log.info('diagnostics.memory_detailed.optimization', id=1, topic='cleanup_empty_short', details='remove entries length <5 & empty')
    _log.info('diagnostics.memory_detailed.optimization', id=2, topic='archive_old', details='move >30d to archive & prune')
    _log.info('diagnostics.memory_detailed.optimization', id=3, topic='improve_metadata', fields=['quality_score','emotional_context','relevance'])
    _log.info('diagnostics.memory_detailed.optimization', id=4, topic='improve_search', details='weighted search + emotional filters + exclude abstract')
    _log.info('diagnostics.memory_detailed.optimization', id=5, topic='monitoring', details='regular stats + pattern detection + alerts')

def create_memory_maintenance_script():
    _log.info('diagnostics.memory_detailed.maintenance_script.create.start')
    
    # Генерируем скрипт обслуживания, подставляя правильный путь к базе
    script_content = """#!/usr/bin/env python3
# memory_maintenance.py (auto-generated placeholder)
# NOTE: This legacy generated script will be replaced by unified maintenance (Task 34).
print('memory_maintenance placeholder - see Task 34 for consolidation')
"""
    
    with open("memory_maintenance.py", "w", encoding="utf-8") as f:
        f.write(script_content)
    
    _log.info('diagnostics.memory_detailed.maintenance_script.created', file='memory_maintenance.py', run_command='python memory_maintenance.py')

if __name__ == "__main__":
    analyze_memory_database()
    suggest_optimizations()
    create_memory_maintenance_script()
    create_memory_maintenance_script()
