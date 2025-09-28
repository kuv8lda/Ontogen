"""Strict validation of proposed tasks list.

Гарантии:
 - Пустой предлагаемый список запрещён, если в реестре уже есть задачи.
 - Любое отсутствие существующего id -> ошибка.
 - (Опционально) проверка соответствия hash, если передан --expect-hash.

Usage:
    python validate_tasks_registry.py --proposed export_current_tasks.json [--expect-hash <hash>]
"""
from __future__ import annotations
import json
import argparse
import sys
from pathlib import Path
import hashlib

REG_PATH = Path(__file__).parent / 'tasks_registry.json'


def load_registry():
    if REG_PATH.exists():
        with REG_PATH.open('r', encoding='utf-8') as f:
            return json.load(f)
    return {"version": 1, "tasks": []}


def calc_hash(tasks_list):
    norm = json.dumps(sorted(tasks_list, key=lambda x: x['id']), ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(norm.encode('utf-8')).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--proposed', required=True, help='Path to proposed tasks list (JSON array)')
    ap.add_argument('--expect-hash', help='Expected sha256 hash of normalized task list')
    args = ap.parse_args()

    reg = load_registry()
    reg_ids = {t['id'] for t in reg.get('tasks', []) if isinstance(t, dict) and 'id' in t}

    proposed_path = Path(args.proposed)
    if not proposed_path.exists():
        print('Proposed file not found:', proposed_path)
        return 2

    try:
        proposed = json.loads(proposed_path.read_text(encoding='utf-8'))
    except Exception as e:
        print('Failed to parse proposed JSON:', e)
        return 2

    if not isinstance(proposed, list):
        print('Proposed JSON must be an array of task objects.')
        return 2

    if len(proposed) == 0 and len(reg_ids) > 0:
        print('ERROR: Proposed list empty while registry has tasks.')
        return 1

    proposed_ids = {t['id'] for t in proposed if isinstance(t, dict) and 'id' in t}
    missing = reg_ids - proposed_ids
    if missing:
        print('ERROR: Proposed list missing existing task ids:', sorted(missing))
        return 1

    if args.expect_hash:
        h = calc_hash([t for t in proposed if isinstance(t, dict) and 'id' in t])
        if h != args.expect_hash:
            print('ERROR: Hash mismatch. expected', args.expect_hash, 'got', h)
            return 1

    print('OK: Strict validation passed.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
