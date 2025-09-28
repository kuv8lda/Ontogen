"""Generate a CSV summary of hits_per_step across experiments.

Produces `logs/hits_per_step_summary.csv` with columns: exp_name, step, hits
"""
from pathlib import Path
import json
import csv
import glob


def find_latest_batch_summary(root: Path):
    files = sorted(root.glob('batch_prefix_events_*.json'))
    return files[-1] if files else None


def main():
    root = Path('logs')
    batch = find_latest_batch_summary(root)
    if not batch:
        print('No batch_prefix_events_*.json found in logs/')
        return
    events = json.loads(batch.read_text(encoding='utf-8'))
    # events are dicts with exp_name, step, hit
    rows = []
    per_exp = {}
    for e in events:
        exp = e.get('exp_name','unknown')
        step = e.get('step', -1)
        hit = e.get('hit', 0)
        per_exp.setdefault(exp, {})
        per_exp[exp][step] = per_exp[exp].get(step, 0) + hit

    out = root / 'hits_per_step_summary.csv'
    with out.open('w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['exp_name','step','hits'])
        for exp, steps in per_exp.items():
            for step, hits in sorted(steps.items()):
                writer.writerow([exp, step, hits])

    print(f'Wrote {out}')


if __name__ == '__main__':
    main()
