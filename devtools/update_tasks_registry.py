"""Update tasks_registry.json with current in-memory task list (NO DELETIONS ALLOWED).

Hard guarantees now:
 - Никогда не удаляем задачи из реестра через этот скрипт.
 - Пустой вход (0 задач), если в реестре уже были задачи, отвергается.
 - Сохраняем журнал изменений в tasks_history.jsonl (append-only).
 - Вычисляем sha256 hash нормализованного списка задач для целостности.

Поля реестра:
    version (int)            -- авто-инкремент при любом добавлении/обновлении.
    tasks (list[task])       -- упорядочено по id.
    last_update (UTC iso)    -- штамп обновления.
    task_count (int)         -- количество задач.
    hash (str)               -- sha256(JSON без пробелов для tasks).

Задачи нельзя удалять данным механизмом: только расширение / обновление.
Удаление выполняется вручную владельцем репо вне скрипта с осознанным редактированием.
"""
from __future__ import annotations
import json
import argparse
import sys
from pathlib import Path
from datetime import datetime, timezone
import hashlib

HISTORY_PATH = Path(__file__).parent / 'tasks_history.jsonl'

REG_PATH = Path(__file__).parent / 'tasks_registry.json'


def load_registry():
    if REG_PATH.exists():
        with REG_PATH.open('r', encoding='utf-8') as f:
            return json.load(f)
    return {"version": 1, "tasks": []}


def save_registry(data):
    tmp = REG_PATH.with_suffix('.json.tmp')
    with tmp.open('w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=False)
    tmp.replace(REG_PATH)


def calc_hash(tasks_list):
    # Нормализуем: сортировка по id, сериализация без пробелов
    norm = json.dumps(sorted(tasks_list, key=lambda x: x['id']), ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(norm.encode('utf-8')).hexdigest()


def append_history(event: dict):
    event['ts'] = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
    with HISTORY_PATH.open('a', encoding='utf-8') as hf:
        hf.write(json.dumps(event, ensure_ascii=False) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--input', '-i', help='Path to current tasks json (export)')
    args = ap.parse_args()

    if not args.input:
        print('Provide --input path to a JSON with current tasks list (array of tasks).')
        return 2

    input_path = Path(args.input)
    if not input_path.exists():
        print('Input file not found:', input_path)
        return 2

    with input_path.open('r', encoding='utf-8') as f:
        try:
            current_tasks = json.load(f)
        except Exception as e:
            print('Failed to parse input JSON:', e)
            return 2

    if not isinstance(current_tasks, list):
        print('Input JSON must be a list of task objects.')
        return 2

    reg = load_registry()
    prev_tasks_list = [t for t in reg.get('tasks', []) if isinstance(t, dict) and 'id' in t]
    prev_map = {t['id']: t for t in prev_tasks_list}
    reg_tasks = {t['id']: t for t in prev_tasks_list}

    incoming_ids = set()
    added = 0
    updated = 0
    for t in current_tasks:
        if not isinstance(t, dict) or 'id' not in t:
            continue
        tid = t['id']
        incoming_ids.add(tid)
        if tid in reg_tasks:
            # merge fields without removing existing keys
            changed = False
            for k, v in t.items():
                if reg_tasks[tid].get(k) != v:
                    reg_tasks[tid][k] = v
                    changed = True
            if changed:
                updated += 1
        else:
            reg_tasks[tid] = t
            added += 1

    # Никакого удаления: пропускаем задачу если её нет во входе, но оставляем в регистре

    previous_count = len(reg.get('tasks', []))
    # Запрет обнуления входом, если ранее что-то было
    if previous_count > 0 and len(current_tasks) == 0:
        print('Refused update: incoming list empty while registry has tasks (deletions not allowed).')
        return 3

    merged_list = list(sorted(reg_tasks.values(), key=lambda x: x['id']))
    # Сохраняем до перезаписи для истории
    old_ids = set(prev_map.keys())
    new_ids = {t['id'] for t in merged_list}
    added_ids = sorted(list(new_ids - old_ids))
    # updated: пересекающиеся id с изменением хотя бы одного поля
    updated_ids = []
    for t in merged_list:
        tid = t['id']
        if tid in prev_map:
            # сравним плоско по ключам
            prev_t = prev_map[tid]
            if any(prev_t.get(k) != v for k, v in t.items()):
                updated_ids.append(tid)
    reg['tasks'] = merged_list
    reg['last_update'] = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
    reg['task_count'] = len(merged_list)
    new_hash = calc_hash(merged_list)
    old_hash = reg.get('hash')
    reg['hash'] = new_hash
    # version bump if list changed (hash diff)
    if old_hash and old_hash != new_hash:
        reg['version'] = reg.get('version', 1) + 1
    elif not old_hash:
        reg['version'] = reg.get('version', 1)

    append_history({
        'action': 'update',
        'added_ids': added_ids,
        'updated_ids': sorted(updated_ids),
        'total': len(merged_list),
        'hash': new_hash,
        'prev_hash': old_hash,
        'added_count': len(added_ids),
        'updated_count': len(updated_ids),
    })


    save_registry(reg)
    print(f'Registry updated. added={added} updated={updated} total={len(merged_list)} hash={new_hash[:12]}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
