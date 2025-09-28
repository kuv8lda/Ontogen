"""Scatter plot: novelty vs curiosity with optional regression line.

Usage:
  python -m scripts.plot_novelty_curiosity --input path/to/scenario.jsonl --out plots/novelty_curiosity.png
If --input is a CSV (dynamic_test*.csv), columns must include novelty & curiosity.
If JSONL (scenario), expects event=scenario.step lines with novelty & curiosity.

Adds a small OLS fit (numpy polyfit) if enough points.
"""
from __future__ import annotations
import argparse, os, json, math
import pandas as pd
import matplotlib.pyplot as plt


def parse_args(argv=None):
    p = argparse.ArgumentParser(description='Scatter novelty vs curiosity')
    p.add_argument('--input', required=True, help='Path to JSONL scenario log or CSV dynamics log')
    p.add_argument('--out', required=False, help='Output PNG path (default: alongside input)')
    p.add_argument('--min-points', type=int, default=5, help='Minimum points to plot/regress')
    return p.parse_args(argv)


def load_df(path: str) -> pd.DataFrame:
    if path.lower().endswith('.csv'):
        df = pd.read_csv(path)
        # heuristic column names
        return df
    # JSONL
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
    for c in ('novelty','curiosity'):
        if c not in df.columns:
            raise SystemExit(f'Missing column {c} in input')
    x = pd.to_numeric(df['novelty'], errors='coerce')
    y = pd.to_numeric(df['curiosity'], errors='coerce')
    mask = (~x.isna()) & (~y.isna())
    x = x[mask]
    y = y[mask]
    if len(x) < args.min_points:
        raise SystemExit(f'Not enough data points ({len(x)}) < min {args.min_points}')
    plt.figure(figsize=(6,5))
    plt.scatter(x, y, alpha=0.6, edgecolors='none')
    plt.xlabel('novelty')
    plt.ylabel('curiosity')
    plt.title('Novelty vs Curiosity')
    # simple regression
    try:
        import numpy as np
        coeffs = np.polyfit(x.values, y.values, 1)
        xs = np.linspace(float(x.min()), float(x.max()), 50)
        ys = coeffs[0]*xs + coeffs[1]
        plt.plot(xs, ys, color='red', linewidth=1.2, label=f'y={coeffs[0]:.3f}x+{coeffs[1]:.3f}')
        plt.legend()
    except Exception:
        pass
    out = args.out or os.path.splitext(args.input)[0] + '_novelty_curiosity.png'
    os.makedirs(os.path.dirname(out), exist_ok=True)
    plt.tight_layout()
    plt.savefig(out, dpi=120)
    print('Saved scatter to', out)
    return 0

if __name__ == '__main__':  # pragma: no cover
    raise SystemExit(main())
