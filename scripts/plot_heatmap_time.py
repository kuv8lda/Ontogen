"""Heatmap over time for novelty & curiosity.

Usage:
  python -m scripts.plot_heatmap_time --input scenario.jsonl --out plots/heatmap.png

If input is CSV: expects columns novelty, curiosity, step or timestamp.
If JSONL scenario: uses sequential order as step.
"""
from __future__ import annotations
import argparse, os, json
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt


def parse_args(argv=None):
    p = argparse.ArgumentParser(description='Heatmap time vs {novelty, curiosity}')
    p.add_argument('--input', required=True)
    p.add_argument('--out', required=False)
    p.add_argument('--bins', type=int, default=50, help='Number of time bins')
    return p.parse_args(argv)


def load_df(path: str) -> pd.DataFrame:
    if path.lower().endswith('.csv'):
        return pd.read_csv(path)
    rows = []
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            line=line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            if obj.get('event') == 'scenario.step':
                rows.append(obj)
    return pd.DataFrame(rows)


def main(argv=None):
    args = parse_args(argv)
    df = load_df(args.input)
    for col in ('novelty','curiosity'):
        if col not in df.columns:
            raise SystemExit(f'Missing column {col}')
    # step axis
    if 'step' not in df.columns:
        df['step'] = range(1, len(df)+1)
    df['novelty'] = pd.to_numeric(df['novelty'], errors='coerce')
    df['curiosity'] = pd.to_numeric(df['curiosity'], errors='coerce')
    # Normalize 0..1
    def norm(s):
        mn, mx = s.min(), s.max()
        return (s - mn) / (mx - mn) if mx > mn else s * 0.0
    df['novelty_n'] = norm(df['novelty'])
    df['curiosity_n'] = norm(df['curiosity'])
    # pivot into 2-row matrix (time along x)
    data = np.vstack([df['novelty_n'].values, df['curiosity_n'].values])
    plt.figure(figsize=(max(6, len(df)/12), 3.2))
    im = plt.imshow(data, aspect='auto', interpolation='nearest', cmap='viridis')
    plt.yticks([0,1], ['novelty','curiosity'])
    plt.xlabel('step')
    plt.colorbar(im, fraction=0.046)
    out = args.out or os.path.splitext(args.input)[0] + '_heatmap.png'
    os.makedirs(os.path.dirname(out), exist_ok=True)
    plt.tight_layout()
    plt.savefig(out, dpi=120)
    print('Saved heatmap to', out)
    return 0

if __name__ == '__main__':  # pragma: no cover
    raise SystemExit(main())
