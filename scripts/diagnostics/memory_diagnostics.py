#!/usr/bin/env python3
"""
Unified memory diagnostics CLI.

Usage:
  python scripts/diagnostics/memory_diagnostics.py summary
  python scripts/diagnostics/memory_diagnostics.py check
  python scripts/diagnostics/memory_diagnostics.py suggest

This file consolidates functionality from older diagnostic scripts and
provides simple subcommands for quick checks.
"""
import argparse
import sys, pathlib

# Ensure project root is on sys.path so scripts can import config when
# executed directly (not via -m). This makes both direct and package runs work.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from collections import Counter
from datetime import datetime
import json
import re
from src.core.logging_bootstrap import get_logger

_log = get_logger()


def _get_client_and_collections(MEMORY_DB_PATH):
    try:
        import chromadb
    except Exception as e:
        raise RuntimeError('chromadb is required for diagnostics: ' + str(e))
    client = chromadb.PersistentClient(path=MEMORY_DB_PATH)
    return client, client.list_collections()


def summary(MEMORY_DB_PATH):
    client, collections = _get_client_and_collections(MEMORY_DB_PATH)
    _log.info('diagnostics.memory.summary.start', collections=len(collections), path=MEMORY_DB_PATH)
    total = 0
    for c in collections:
        try:
            res = c.get()
            cnt = len(res.get('ids', []))
            _log.info('diagnostics.memory.summary.collection_count', name=c.name, items=cnt)
            total += cnt
        except Exception as e:
            _log.warning('diagnostics.memory.summary.read_error', name=c.name, error=str(e))
    _log.info('diagnostics.memory.summary.total', items=total)


def detailed_report(MEMORY_DB_PATH):
    client, collections = _get_client_and_collections(MEMORY_DB_PATH)
    all_memories = []
    for c in collections:
        try:
            res = c.get()
        except Exception as e:
            _log.warning('diagnostics.memory.detailed.read_error', name=c.name, error=str(e))
            continue
        cnt = len(res.get('ids', []))
        _log.info('diagnostics.memory.detailed.collection_header', name=c.name, items=cnt)
        types, speakers = [], []
        for i, doc in enumerate(res.get('documents', [])):
            meta = res.get('metadatas', [])
            metadata = meta[i] if i < len(meta) else {}
            types.append(metadata.get('type', 'unknown'))
            speakers.append(metadata.get('speaker', 'unknown'))
            all_memories.append({'text': doc, 'meta': metadata, 'id': res['ids'][i]})
        _log.info('diagnostics.memory.detailed.collection_stats', name=c.name, types=dict(Counter(types)), speakers=dict(Counter(speakers)))

    # quick content checks
    texts = [m['text'] for m in all_memories]
    if texts:
        lengths = [len(t) for t in texts]
    _log.info('diagnostics.memory.detailed.content_summary', avg_len=sum(lengths)/len(lengths), count=len(lengths))
    short = sum(1 for l in lengths if l < 5)
    _log.info('diagnostics.memory.detailed.content_short', threshold=5, count=short)
    dup = len(texts) - len(set(texts))
    _log.info('diagnostics.memory.detailed.content_duplicates', duplicates=dup)


def suggest(MEMORY_DB_PATH):
    _log.info('diagnostics.memory.suggest.header')
    _log.info('diagnostics.memory.suggest.item', action='run_maintenance', command='scripts/maintenance.py --dry-run')
    _log.info('diagnostics.memory.suggest.item', action='add_filters', note='drop empty/short or fairy-tale-like content')
    _log.info('diagnostics.memory.suggest.item', action='archive_old', note='archive old memories into separate collection')


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument('cmd', choices=['summary', 'detailed', 'suggest'], help='command')
    p.add_argument('--db', default=None, help='path to MEMORY_DB_PATH (overrides config)')
    return p.parse_args()


def main():
    args = parse_args()
    if args.db:
        MEM = args.db
    else:
        from config import MEMORY_DB_PATH
        MEM = MEMORY_DB_PATH

    if args.cmd == 'summary':
        summary(MEM)
    elif args.cmd == 'detailed':
        detailed_report(MEM)
    elif args.cmd == 'suggest':
        suggest(MEM)


if __name__ == '__main__':
    main()
