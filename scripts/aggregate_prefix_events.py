"""Агрегировать prefix-match события по папкам экспериментов.

Для каждой папки `logs/exp_*` скрипт:
 - ищет `stdout.log.prefix_events.json` (best-effort, с retry)
 - считает агрегаты: total_hits, events_count, hits_per_step
 - обновляет/создаёт `logs/exp_*/summary.json`, добавляя поле `prefix_events_summary`

Параллельно формирует единый файл `logs/batch_prefix_events_<ts>.json` с объединёнными событиями
(каждое событие помечено полем `exp_name`).

Usage:
  python scripts/aggregate_prefix_events.py
"""
from pathlib import Path
import json
import time
from datetime import datetime, timezone


def read_json_retry(p: Path, attempts=5, delay=0.3):
    for i in range(attempts):
        try:
            return json.loads(p.read_text(encoding='utf-8'))
        except Exception as e:
            last = e
            time.sleep(delay)
    raise last


def make_summary(events):
    total_hits = sum(e.get('hit', 0) for e in events)
    events_count = len(events)
    hits_per_step = {}
    mins = None
    maxs = None
    for e in events:
        step = e.get('step') if e.get('step') is not None else -1
        hits_per_step[step] = hits_per_step.get(step, 0) + e.get('hit', 0)
        rem = e.get('remaining')
        if rem is not None:
            if mins is None or rem < mins:
                mins = rem
            if maxs is None or rem > maxs:
                maxs = rem
    return {
        'total_hits': total_hits,
        'events_count': events_count,
        'hits_per_step': hits_per_step,
        'min_remaining': mins,
        'max_remaining': maxs,
    }


def main():
    root = Path('logs')
    exps = sorted([p for p in root.iterdir() if p.is_dir() and p.name.startswith('exp_')])
    batch_events = []
    per_exp_summaries = {}

    for exp in exps:
        pe = exp / 'stdout.log.prefix_events.json'
        if not pe.exists():
            print(f"Skipping {exp.name}: no prefix events file {pe}")
            continue
        try:
            events = read_json_retry(pe)
        except Exception as e:
            print(f"Failed to read {pe}: {e}")
            continue

        # compute summary
        summary = make_summary(events)

        # update per-experiment summary.json
        summary_file = exp / 'summary.json'
        current = {}
        if summary_file.exists():
            try:
                current = json.loads(summary_file.read_text(encoding='utf-8'))
            except Exception:
                current = {}
    current['prefix_events_summary'] = summary
    current['prefix_events_summary_generated_at'] = datetime.now(timezone.utc).isoformat() + 'Z'
    summary_file.write_text(json.dumps(current, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f"Updated {summary_file}")

        # attach exp meta to each event and collect
        for e in events:
            be = dict(e)
            be['exp_name'] = exp.name
            batch_events.append(be)

        per_exp_summaries[exp.name] = summary

    # write batch file
    if batch_events:
        ts = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
        out = root / f'batch_prefix_events_{ts}.json'
        out.write_text(json.dumps(batch_events, ensure_ascii=False, indent=2), encoding='utf-8')
        print(f"Wrote batch events: {out}")
        # also write small batch summary
        batch_summary = {
            'generated_at': datetime.now(timezone.utc).isoformat() + 'Z',
            'exp_count': len(per_exp_summaries),
            'per_exp': per_exp_summaries,
        }
        bs = root / f'batch_prefix_summary_{ts}.json'
        bs.write_text(json.dumps(batch_summary, ensure_ascii=False, indent=2), encoding='utf-8')
        print(f"Wrote batch summary: {bs}")
    else:
        print("No prefix events found in any exp_*/ folders")


if __name__ == '__main__':
    main()
