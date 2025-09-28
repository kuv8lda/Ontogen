"""Rolling cross-correlation between novelty and curiosity.

Usage:
  python -m scripts.plot_cross_corr --input scenario.jsonl --window 20 --out plots/cross_corr.png
"""
from __future__ import annotations
import argparse, os, json
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt


def parse_args(argv=None):
    p = argparse.ArgumentParser(description='Rolling cross-correlation novelty<->curiosity')
    p.add_argument('--input', required=True)
    p.add_argument('--window', type=int, default=20)
    p.add_argument('--out', required=False)
    return p.parse_args(argv)


def load_df(path: str) -> pd.DataFrame:
    if path.lower().endswith('.csv'):
        return pd.read_csv(path)
    rows = []
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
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
    for c in ('novelty','curiosity'):
        if c not in df.columns:
            raise SystemExit(f'Missing {c}')
    df['novelty'] = pd.to_numeric(df['novelty'], errors='coerce')
    df['curiosity'] = pd.to_numeric(df['curiosity'], errors='coerce')
    if 'step' not in df.columns:
        df['step'] = range(1, len(df)+1)
    w = max(3, int(args.window))
    corrs = []
    steps = []
    vals_n = df['novelty'].values
    vals_c = df['curiosity'].values
    for i in range(len(df)):
        if i+1 < w:
            continue
        a = vals_n[i+1-w:i+1]
        b = vals_c[i+1-w:i+1]
        if np.all(np.isfinite(a)) and np.all(np.isfinite(b)):
            if np.std(a) > 1e-9 and np.std(b) > 1e-9:
                corrs.append(float(np.corrcoef(a,b)[0,1]))
                steps.append(int(df['step'].iloc[i]))
    if not corrs:
        raise SystemExit('Not enough data for rolling correlation')
    plt.figure(figsize=(6,4))
    plt.plot(steps, corrs, marker='o', linewidth=1.2)
    plt.axhline(0.0, color='gray', linestyle='--', linewidth=0.8)
    plt.xlabel('step')
    plt.ylabel(f'corr (window={w})')
    plt.title('Rolling cross-correlation novelty vs curiosity')
    out = args.out or os.path.splitext(args.input)[0] + '_cross_corr.png'
    os.makedirs(os.path.dirname(out), exist_ok=True)
    plt.tight_layout()
    plt.savefig(out, dpi=130)
    print('Saved cross-corr plot to', out)
    return 0

if __name__ == '__main__':  # pragma: no cover
    raise SystemExit(main())
