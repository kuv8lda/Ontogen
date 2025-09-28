"""Memory maintenance utilities (consolidated).

Provides: backup, clean, archive, health-check. Safe by default (dry-run).
"""
from datetime import datetime, timedelta
import os
import shutil
import logging
try:
    from src.core.logging_bootstrap import get_logger as _get_struct_logger  # type: ignore
    _struct_log = _get_struct_logger()
except Exception:
    _struct_log = logging.getLogger('ontogen.memory_maintenance')


DRY_RUN = True


def _get_client(path):
    try:
        import chromadb
    except Exception as e:
        raise RuntimeError('chromadb required: ' + str(e))
    return chromadb.PersistentClient(path=path)


def backup_memory_db(MEMORY_DB_PATH, backup_root=None):
    if backup_root is None:
        backup_root = os.path.join(os.getcwd(), 'backups')
    src = os.path.abspath(MEMORY_DB_PATH)
    if not os.path.exists(src):
        if _struct_log:
            _struct_log.warning('memory.backup.not_found', src=src)
        return None
    os.makedirs(backup_root, exist_ok=True)
    dst = os.path.join(backup_root, f"memory_db_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
    if DRY_RUN:
        if _struct_log:
            _struct_log.info('memory.backup.dry_run', src=src, dst=dst)
        return dst
    try:
        shutil.copytree(src, dst)
        if _struct_log:
            _struct_log.info('memory.backup.created', dst=dst)
        return dst
    except Exception as e:
        if _struct_log:
            _struct_log.error('memory.backup.failed', error=str(e))
        return None


def clean_empty_and_short(MEMORY_DB_PATH, min_len=5):
    client = _get_client(MEMORY_DB_PATH)
    collections = client.list_collections()
    total_deleted = 0
    for c in collections:
        res = c.get()
        to_delete = []
        for i, doc in enumerate(res.get('documents', [])):
            if not doc or not doc.strip() or len(doc.strip()) < min_len:
                to_delete.append(res['ids'][i])
        if to_delete:
            total_deleted += len(to_delete)
            if DRY_RUN:
                if _struct_log:
                    _struct_log.info('memory.clean.dry_run', count=len(to_delete), collection=c.name)
            else:
                c.delete(ids=to_delete)
                if _struct_log:
                    _struct_log.info('memory.clean.deleted', count=len(to_delete), collection=c.name)
    if _struct_log:
        _struct_log.info('memory.clean.total', total_deleted=total_deleted)


def archive_old(MEMORY_DB_PATH, days_threshold=30):
    client = _get_client(MEMORY_DB_PATH)
    collections = client.list_collections()
    try:
        archive = client.get_collection('ontogen_archive')
    except Exception:
        archive = client.create_collection(name='ontogen_archive', metadata={'description': 'Archive'})

    total_archived = 0
    for c in collections:
        if c.name == 'ontogen_archive':
            continue
        res = c.get()
        to_archive = []
        for i, metadata in enumerate(res.get('metadatas', [])):
            ts = metadata.get('timestamp')
            if not ts:
                continue
            try:
                t = datetime.fromisoformat(ts)
            except Exception:
                continue
            if datetime.now() - t > timedelta(days=days_threshold):
                to_archive.append(i)

        if to_archive:
            docs = [res['documents'][i] for i in to_archive]
            metas = [res.get('metadatas', [])[i] for i in to_archive]
            ids = [res['ids'][i] for i in to_archive]
            total_archived += len(ids)
            if DRY_RUN:
                if _struct_log:
                    _struct_log.info('memory.archive.dry_run', count=len(ids), collection=c.name)
            else:
                archive.add(documents=docs, metadatas=metas, ids=[f"arch_{i}" for i in ids])
                c.delete(ids=ids)
                if _struct_log:
                    _struct_log.info('memory.archive.archived', count=len(ids), collection=c.name)

    if _struct_log:
        _struct_log.info('memory.archive.total', total_archived=total_archived)


def health_check(MEMORY_DB_PATH):
    client = _get_client(MEMORY_DB_PATH)
    collections = client.list_collections()
    report = {}
    for c in collections:
        res = c.get()
        cnt = len(res.get('ids', []))
        empty = sum(1 for d in res.get('documents', []) if not d or not d.strip())
        short = sum(1 for d in res.get('documents', []) if len(d.strip()) < 5)
        report[c.name] = {'count': cnt, 'empty': empty, 'short': short}
    if _struct_log:
        _struct_log.info('memory.health.report', report=report)
    return report


if __name__ == '__main__':
    # simple CLI
    import argparse
    from config import MEMORY_DB_PATH

    p = argparse.ArgumentParser()
    p.add_argument('cmd', choices=['backup', 'clean', 'archive', 'health'])
    p.add_argument('--no-dry', action='store_true')
    args = p.parse_args()
    if args.no_dry:
        DRY_RUN = False

    if args.cmd == 'backup':
        backup_memory_db(MEMORY_DB_PATH)
    elif args.cmd == 'clean':
        clean_empty_and_short(MEMORY_DB_PATH)
    elif args.cmd == 'archive':
        archive_old(MEMORY_DB_PATH)
    elif args.cmd == 'health':
        health_check(MEMORY_DB_PATH)
