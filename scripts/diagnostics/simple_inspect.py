# simple_inspect.py
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import chromadb
import os
from pathlib import Path
from src.core.logging_bootstrap import get_logger

_log = get_logger()

def inspect_memory():
    _log.info('diagnostics.simple_inspect.start', banner="Инспектор памяти Онтогена")
    
    # Проверяем существование папки memory_db
    from config import MEMORY_DB_PATH
    memory_path = Path(MEMORY_DB_PATH)
    if not memory_path.exists():
        _log.warning('diagnostics.simple_inspect.memory_path_missing', path=str(memory_path))
        _log.info('diagnostics.simple_inspect.empty_state', note='Онтоген еще не сохранил воспоминаний')
        return
    
    client = chromadb.PersistentClient(path=MEMORY_DB_PATH)
    
    # Получаем список всех коллекций
    try:
        collections = client.list_collections()
        _log.info('diagnostics.simple_inspect.collections_found', count=len(collections))

        if not collections:
            _log.info('diagnostics.simple_inspect.no_collections', message='Коллекции пусты - воспоминаний нет')
            return

        for collection in collections:
            _log.info('diagnostics.simple_inspect.collection.header', name=collection.name, metadata=collection.metadata)

            try:
                # Получаем данные из коллекции
                results = collection.get()
                total_items = len(results['ids'])
                _log.info('diagnostics.simple_inspect.collection.count', name=collection.name, total=total_items)

                if total_items > 0:
                    sample_n = min(5, total_items)
                    _log.info('diagnostics.simple_inspect.collection.last_header', name=collection.name, sample=sample_n)

                    for i in range(sample_n):
                        doc = results['documents'][i]
                        metadata = results['metadatas'][i] if results['metadatas'] and i < len(results['metadatas']) else {}
                        speaker = metadata.get('speaker', 'unknown')
                        mem_type = metadata.get('type', 'unknown')
                        _log.info('diagnostics.simple_inspect.collection.sample_entry', idx=i+1, speaker=speaker, type=mem_type, preview=doc[:120])

                # Статистика по speaker
                if total_items > 0 and results['metadatas']:
                    speakers = {}
                    for metadata in results['metadatas']:
                        speaker = metadata.get('speaker', 'unknown')
                        speakers[speaker] = speakers.get(speaker, 0) + 1
                    _log.info('diagnostics.simple_inspect.collection.speakers_stats', name=collection.name, speakers=speakers)

            except Exception as e:
                _log.error('diagnostics.simple_inspect.collection.read_error', name=collection.name, error=str(e))

    except Exception as e:
        _log.error('diagnostics.simple_inspect.collections_error', error=str(e))

if __name__ == "__main__":
    inspect_memory()