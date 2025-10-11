"""Advanced dynamics analysis for Ontogen.

Reads logs/dynamics_full.csv and (optionally) dynamic_test_*.csv to produce:
1. Correlation heatmap across key continuous variables.
2. Rolling cross-correlation plots (novelty vs curiosity, sentiment vs valence).
3. Distribution plots for novelty, sentiment, surprise.
4. Enriched summary JSON with stats & top sentiment samples.

Usage (PowerShell):
  python -m scripts.analyze_dynamics --dynamics logs/dynamics_full.csv --window 80 --out-dir logs/dyn_analysis

If dynamics_full.csv absent, exits gracefully.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Optional, List, Dict, Any


def _lazy():  # lazy import heavy deps
    import importlib
    mods = {}
    for name in ("pandas", "numpy", "matplotlib", "matplotlib.pyplot", "seaborn"):
        try:
            mods[name] = importlib.import_module(name)
        except Exception as e:  # pragma: no cover
            print(f"[analyze_dynamics] Missing dependency {name}: {e}", file=sys.stderr)
            raise
    return mods


def load_csv(path: str):
    if not os.path.exists(path):
        print(f"[analyze_dynamics] File not found: {path}")
        return None
    mods = _lazy()
    pd = mods["pandas"]
    try:
        df = pd.read_csv(path)
    except Exception as e:
        print(f"[analyze_dynamics] Failed to read {path}: {e}")
        return None
    if df.empty:
        print(f"[analyze_dynamics] Empty CSV: {path}")
        return None
    return df


def correlation_heatmap(df, out_dir: Path):
    mods = _lazy()
    pd = mods["pandas"]
    sns = mods["seaborn"]
    plt = mods["matplotlib.pyplot"]

    # extract key numeric columns if present
    cols = [c for c in ["novelty", "sentiment", "surprise", "prediction_error", "trust", "valence", "curiosity"] if c in df.columns]
    if not cols:
        print("[analyze_dynamics] No numeric columns for heatmap.")
        return
    sub = df[cols].copy()
    # convert to numeric (ignore errors)
    for c in sub.columns:
        sub[c] = pd.to_numeric(sub[c], errors='coerce')
    corr = sub.corr(method='pearson')
    plt.figure(figsize=(1.1*len(cols)+2, 1.1*len(cols)+2))
    sns.heatmap(corr, annot=True, fmt='.2f', cmap='coolwarm', vmin=-1, vmax=1, square=True)
    plt.title('Correlation heatmap')
    out = out_dir / 'corr_heatmap.png'
    plt.tight_layout()
    plt.savefig(out, dpi=150)
    print(f"[analyze_dynamics] Wrote {out}")
    plt.close()


def rolling_cross(df, window: int, out_dir: Path):
    mods = _lazy()
    np = mods["numpy"]
    plt = mods["matplotlib.pyplot"]

    def _roll(a, b):
        # compute rolling correlation a vs b
        vals = [float('nan')]*len(a)
        for i in range(window-1, len(a)):
            seg_a = a[i-window+1:i+1]
            seg_b = b[i-window+1:i+1]
            if seg_a.std() == 0 or seg_b.std() == 0:
                vals[i] = float('nan')
            else:
                vals[i] = float(np.corrcoef(seg_a, seg_b)[0,1])
        return vals

    pairs = []
    if 'novelty' in df.columns and 'curiosity' in df.columns:
        pairs.append(('novelty','curiosity'))
    if 'sentiment' in df.columns and 'valence' in df.columns:
        pairs.append(('sentiment','valence'))
    if not pairs:
        print('[analyze_dynamics] No variable pairs for rolling cross-correlation.')
        return
    for a,b in pairs:
        series_a = df[a]
        series_b = df[b]
        try:
            import pandas as _p
            series_a = _p.to_numeric(series_a, errors='coerce')
            series_b = _p.to_numeric(series_b, errors='coerce')
        except Exception:
            pass
        vals = _roll(series_a.values, series_b.values)
        plt.figure(figsize=(9,3))
        plt.plot(vals, label=f'rolling corr {a} vs {b} (w={window})')
        plt.axhline(0.0, color='black', linewidth=0.8)
        plt.ylabel('corr')
        plt.xlabel('index')
        plt.legend()
        plt.tight_layout()
        out = out_dir / f'rolling_corr_{a}_{b}.png'
        plt.savefig(out, dpi=140)
        print(f"[analyze_dynamics] Wrote {out}")
        plt.close()


def distributions(df, out_dir: Path):
    mods = _lazy()
    sns = mods["seaborn"]
    plt = mods["matplotlib.pyplot"]
    pd = mods["pandas"]

    cols = [c for c in ['novelty','sentiment','surprise','prediction_error'] if c in df.columns]
    if not cols:
        return
    for c in cols:
        try:
            series = pd.to_numeric(df[c], errors='coerce')
            plt.figure(figsize=(5,3))
            sns.histplot(series, kde=True, bins=40, stat='density')
            plt.title(f'Distribution: {c}')
            plt.tight_layout()
            out = out_dir / f'dist_{c}.png'
            plt.savefig(out, dpi=140)
            print(f"[analyze_dynamics] Wrote {out}")
            plt.close()
        except Exception:
            pass


def _enriched_summary(df, out_dir: Path):
    import json, math
    mods = _lazy()
    pd = mods["pandas"]
    num_cols = [c for c in df.columns if c in ('novelty','sentiment','surprise','prediction_error','curiosity','valence','trust','arousal')]
    stats: Dict[str, Dict[str, Any]] = {}
    for c in num_cols:
        series = pd.to_numeric(df[c], errors='coerce').dropna()
        if series.empty:
            continue
        q = series.quantile([0.05,0.25,0.5,0.75,0.95])
        stats[c] = {
            'count': int(series.count()),
            'mean': float(series.mean()),
            'median': float(series.median()),
            'std': float(series.std(ddof=0)) if series.count() > 1 else 0.0,
            'min': float(series.min()),
            'max': float(series.max()),
            'p05': float(q.loc[0.05]), 'p25': float(q.loc[0.25]), 'p50': float(q.loc[0.5]),
            'p75': float(q.loc[0.75]), 'p95': float(q.loc[0.95])
        }
    top_pos: List[Dict[str, Any]] = []
    top_neg: List[Dict[str, Any]] = []
    if 'sentiment' in df.columns:
        sdf = pd.to_numeric(df['sentiment'], errors='coerce')
        df['_sent_num'] = sdf
        text_col = None
        for cand in ('user_input','reply_preview','text'):
            if cand in df.columns:
                text_col = cand
                break
        try:
            pos_df = df.sort_values('_sent_num', ascending=False).head(5)
            neg_df = df.sort_values('_sent_num', ascending=True).head(5)
            def _extract(rows):
                out = []
                for _, r in rows.iterrows():
                    item = {'sentiment': float(r['_sent_num']) if not math.isnan(r['_sent_num']) else None}
                    if text_col:
                        item['text_preview'] = str(r.get(text_col,''))[:120]
                    out.append(item)
                return out
            top_pos = _extract(pos_df)
            top_neg = _extract(neg_df)
        except Exception:
            pass
        try:
            df.drop(columns=['_sent_num'], inplace=True)
        except Exception:
            pass
    out = {'event': 'dynamics.summary', 'stats': stats, 'top_pos_sentiment': top_pos, 'top_neg_sentiment': top_neg}
    try:
        with open(out_dir / 'summary.json', 'w', encoding='utf-8') as f:
            json.dump(out, f, ensure_ascii=False, indent=2)
        print(f"[analyze_dynamics] Wrote {out_dir / 'summary.json'}")
    except Exception:
        pass


def main(argv: Optional[list[str]] = None):
    parser = argparse.ArgumentParser(description='Advanced dynamics analysis')
    parser.add_argument('--dynamics', default='logs/dynamics_full.csv')
    parser.add_argument('--window', type=int, default=60)
    parser.add_argument('--out-dir', default='logs/dyn_analysis')
    args = parser.parse_args(argv)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    df = load_csv(args.dynamics)
    if df is None:
        return 1
    # unify curiosity column if stored under different key (curiosity vs curiosity_after)
    if 'curiosity_after' in df.columns and 'curiosity' not in df.columns:
        df['curiosity'] = df['curiosity_after']

    correlation_heatmap(df, out_dir)
    rolling_cross(df, args.window, out_dir)
    distributions(df, out_dir)
    _enriched_summary(df, out_dir)
    return 0


if __name__ == '__main__':  # pragma: no cover
    raise SystemExit(main())
