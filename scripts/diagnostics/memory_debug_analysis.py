"""Detailed memory debugging analysis (migrated to structured logging).

Legacy diagnostic script; prints replaced with LoggingPort usage.
TODO (Task 32): mark deprecated in README and consolidate into unified maintenance tool.
"""
import chromadb
from collections import Counter
from src.core.logging_bootstrap import get_logger

_log = get_logger()

def analyze_memory_content():
    _log.info('diagnostics.memory_debug.start', banner='ДЕТАЛЬНЫЙ АНАЛИЗ СОДЕРЖИМОГО ПАМЯТИ ОНТОГЕНА')
    
    try:
        from config import MEMORY_DB_PATH
        client = chromadb.PersistentClient(path=MEMORY_DB_PATH)
        collection = client.get_collection('ontogen_experiences')
        items = collection.get()
        _log.info('diagnostics.memory_debug.total_entries', total=len(items['ids']))
        _log.info('diagnostics.memory_debug.entries.header')

        abstract_patterns_found = False
        corrupted_entries = 0

        for i, (doc_id, document, metadata) in enumerate(zip(items['ids'], items['documents'], items['metadatas'])):
            speaker = metadata.get('speaker', 'unknown')
            mem_type = metadata.get('type', 'unknown')
            _log.info('diagnostics.memory_debug.entry', idx=i+1, speaker=speaker, type=mem_type, text=document, id=doc_id)

            # Проверка на абстрактные образы
            if any(pattern in document.lower() for pattern in ['олобкаро', 'лу', 'колобок']):
                _log.warning('diagnostics.memory_debug.abstract_pattern', idx=i+1, pattern_detected=True)
                abstract_patterns_found = True

            # Проверка на поврежденные записи
            if not document.strip() or len(document.strip()) < 3:
                _log.warning('diagnostics.memory_debug.corrupted_empty_or_short', idx=i+1)
                corrupted_entries += 1
            elif any(char in document for char in ['\\x', '\\u']):
                _log.warning('diagnostics.memory_debug.corrupted_special_chars', idx=i+1)
                corrupted_entries += 1

        _log.info('diagnostics.memory_debug.stats.speakers.header')
        speakers = Counter([meta.get('speaker', 'unknown') for meta in items['metadatas']])
        for speaker, count in speakers.most_common():
            _log.info('diagnostics.memory_debug.stats.speaker', speaker=speaker, count=count)

        _log.info('diagnostics.memory_debug.stats.types.header')
        types = Counter([meta.get('type', 'unknown') for meta in items['metadatas']])
        for mem_type, count in types.most_common():
            _log.info('diagnostics.memory_debug.stats.type', type=mem_type, count=count)

        _log.info('diagnostics.memory_debug.problems.header')
        if abstract_patterns_found:
            _log.warning('diagnostics.memory_debug.problems.abstract_patterns', patterns=['олобкаро','лу','колобок'])
        if corrupted_entries > 0:
            _log.warning('diagnostics.memory_debug.problems.corrupted', count=corrupted_entries)
        if not abstract_patterns_found and corrupted_entries == 0:
            _log.info('diagnostics.memory_debug.problems.none')

        total_entries = len(items['ids'])
        quality_score = (total_entries - corrupted_entries) / total_entries if total_entries > 0 else 1.0
        _log.info('diagnostics.memory_debug.quality.score', score=quality_score)
        if quality_score < 0.8:
            _log.warning('diagnostics.memory_debug.quality.needs_cleanup', threshold=0.8)
        
    except Exception as e:
        _log.error('diagnostics.memory_debug.error', error=str(e))

def identify_potential_bugs():
    _log.info('diagnostics.memory_debug.bugs.header')
    _log.info('diagnostics.memory_debug.bug', id=1, topic='abstract_patterns', risk='memory_pollution', mitigation='filter patterns at save')
    _log.info('diagnostics.memory_debug.bug', id=2, topic='corrupted_entries', risk='search_quality', mitigation='validate & clean')
    _log.info('diagnostics.memory_debug.bug', id=3, topic='context_loop', risk='looping_context', mitigation='improve reset logic')
    _log.info('diagnostics.memory_debug.bug', id=4, topic='prompt_confusion', risk='confused_generation', mitigation='separate contexts')

def suggest_immediate_fixes():
    _log.info('diagnostics.memory_debug.fixes.header')
    _log.info('diagnostics.memory_debug.fix', id=1, action='cleanup_memory', command='python memory_maintenance.py')
    _log.info('diagnostics.memory_debug.fix', id=2, action='filter_abstract_patterns', code_snippet="if any(p in text for p in ['олобкаро','лу','колобок']): return None")
    _log.info('diagnostics.memory_debug.fix', id=3, action='improve_loop_detection', details='enhance _should_reset_context with pattern/emotion checks')
    _log.info('diagnostics.memory_debug.fix', id=4, action='safe_mode', details='force calm, limit operations, scenic observations')

if __name__ == "__main__":
    analyze_memory_content()
    identify_potential_bugs()
    suggest_immediate_fixes()
    
    _log.info('diagnostics.memory_debug.execution.next', command='python memory_maintenance.py', note='перезапустить после очистки')
