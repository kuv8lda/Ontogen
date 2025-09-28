"""Aggregate multiple scenario JSONL logs into a single JSON summary or CSV.

Usage (example):
  python -m scripts.aggregate_scenarios --glob "logs/scenarios/*.jsonl" --out summary.json

Values: бережность (опциональные зависимости), устойчивость (пропускает битые строки).
"""
from __future__ import annotations
import argparse, json, glob, os, csv, sys
from typing import List, Dict, Any

def parse_args(argv=None):
    p = argparse.ArgumentParser(description='Aggregate scenario JSONL logs')
    p.add_argument('--glob', required=True, help='Glob for scenario jsonl files')
    p.add_argument('--out', required=True, help='Output file (.json or .csv)')
    return p.parse_args(argv)

def read_summary(path: str) -> Dict[str, Any] | None:
    try:
        last = None
        with open(path, 'r', encoding='utf-8') as f:
            for line in f:
                if not line.strip():
                    continue
                try:
                    obj = json.loads(line)
                except Exception:
                    continue
                if obj.get('event') == 'scenario.summary':
                    last = obj
        return last
    except Exception:
        return None

def aggregate(pattern: str) -> List[Dict[str, Any]]:
    out = []
    for p in glob.glob(pattern):
        if not p.lower().endswith('.jsonl'):
            continue
        summ = read_summary(p)
        if summ:
            out.append({
                'scenario': summ.get('scenario'),
                'steps': summ.get('steps'),
                'violations_total': summ.get('violations_total'),
                'violations_keys': ','.join(summ.get('violations_keys') or []),
                'duration_ms': summ.get('duration_ms'),
                'source_file': os.path.basename(p)
            })
    return out

def write_output(rows: List[Dict[str, Any]], out_path: str):
    if out_path.lower().endswith('.json'):
        with open(out_path, 'w', encoding='utf-8') as f:
            json.dump({'scenarios': rows}, f, ensure_ascii=False, indent=2)
    elif out_path.lower().endswith('.csv'):
        if not rows:
            with open(out_path, 'w', newline='', encoding='utf-8') as f:
                f.write('scenario,steps,violations_total,violations_keys,duration_ms,source_file\n')
            return
        fieldnames = list(rows[0].keys())
        with open(out_path, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            for r in rows:
                w.writerow(r)
    else:
        raise ValueError('Unsupported output format (use .json or .csv)')

def main(argv=None):
    args = parse_args(argv)
    rows = aggregate(args.glob)
    write_output(rows, args.out)
    print(f"Aggregated {len(rows)} scenarios -> {args.out}")
    return 0

if __name__ == '__main__':  # pragma: no cover
    raise SystemExit(main())
