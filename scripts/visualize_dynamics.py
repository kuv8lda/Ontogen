"""Visualization utility for Ontogen dynamics.

Generates scatter plot (novelty vs curiosity_after) and rolling correlation plot
from logs/dynamics_full.csv produced by core dynamics logging.

Usage:
    python -m scripts.visualize_dynamics --csv logs/dynamics_full.csv --window 50 --out-prefix outputs/dyn

Outputs:
    <prefix>_scatter.png / .svg
    <prefix>_rolling_corr.png / .svg

Safe to run even if some columns are missing; will emit warnings.
"""
from __future__ import annotations

import argparse
import os
import glob
import json
import sys
from typing import Optional
import logging
try:  # попытка использовать общий bootstrap
    from src.core.logging_bootstrap import get_logger as _get_struct_logger  # type: ignore
    _log = _get_struct_logger()
except Exception:  # pragma: no cover
    _log = logging.getLogger('ontogen.visualize_dynamics')

# Lazy-import heavy deps to avoid forcing them for non-visual workflows

def _lazy_import():  # type: ignore[override]
    import importlib
    mods = {}
    for name in ("pandas", "matplotlib", "matplotlib.pyplot", "numpy"):
        try:
            mods[name] = importlib.import_module(name)
        except ImportError as e:  # pragma: no cover
            _log.error('visualize_dynamics.missing_dependency', dependency=name, error=str(e))
            raise
    return mods

REQUIRED_SCATTER_COLS = ["novelty", "curiosity_after"]  # curiosity_after может отсутствовать (старый формат)
OPTIONAL_BASE_COLS = [
    "step", "prediction_error", "intent", "curiosity_before", "trust_before", "trust_after"
]


def _find_latest_dynamic_test(logs_dir: str) -> str | None:
    pattern = os.path.join(logs_dir, 'dynamic_test_*.csv')
    files = glob.glob(pattern)
    if not files:
        return None
    files.sort(key=lambda p: os.path.getmtime(p), reverse=True)
    return files[0]


def load_dataframe(path: str):
    mods = _lazy_import()
    pd = mods["pandas"]
    if os.path.exists(path):
        return pd.read_csv(path)
    # fallback: search latest dynamic_test_*.csv and attempt reconstruction
    logs_dir = os.path.dirname(path) or 'logs'
    fallback = _find_latest_dynamic_test(logs_dir)
    if not fallback:
        raise FileNotFoundError(f"CSV file not found: {path}")
    _log.info('visualize_dynamics.fallback_csv', fallback=fallback)
    df = pd.read_csv(fallback)
    # Attempt to synthesize curiosity_after from columns or state_after json if present
    if 'curiosity_after' not in df.columns:
        if 'curiosity' in df.columns:  # some formats
            df['curiosity_after'] = df['curiosity']
        elif 'state_after' in df.columns:
            extracted = []
            for v in df['state_after']:
                try:
                    if isinstance(v, str):
                        obj = json.loads(v)
                        extracted.append(obj.get('curiosity', None))
                    else:
                        extracted.append(None)
                except Exception:
                    extracted.append(None)
            df['curiosity_after'] = extracted
    return df


def ensure_columns(df, cols):
    missing = [c for c in cols if c not in df.columns]
    if missing:
        _log.warning('visualize_dynamics.missing_columns', missing=missing)
    return missing


def scatter_plot(df, out_prefix: str):
    mods = _lazy_import()
    plt = mods["matplotlib.pyplot"]

    missing = ensure_columns(df, REQUIRED_SCATTER_COLS)
    if missing:
        _log.warning('visualize_dynamics.scatter.skipped_missing_required', missing=missing)
        return

    novelty = df["novelty"]
    # allow legacy column name "curiosity" if curiosity_after absent
    curiosity_col = "curiosity_after" if "curiosity_after" in df.columns else ("curiosity" if "curiosity" in df.columns else None)
    if curiosity_col is None:
        _log.warning('visualize_dynamics.scatter.no_curiosity_column')
        return
    curiosity = df[curiosity_col]

    fig, ax = plt.subplots(figsize=(7, 5))
    sc = ax.scatter(novelty, curiosity, s=10, alpha=0.6, c=df.get("prediction_error"), cmap="viridis")
    ax.set_xlabel("Novelty")
    ax.set_ylabel("Curiosity (after)")
    ax.set_title("Novelty vs Curiosity")

    if "prediction_error" in df.columns:
        cbar = plt.colorbar(sc, ax=ax)
        cbar.set_label("Prediction Error")

    for ext in ("png", "svg"):
        out_path = f"{out_prefix}_scatter.{ext}"
        fig.savefig(out_path, dpi=150)
    _log.info('visualize_dynamics.scatter.wrote', path=out_path)
    plt.close(fig)


def rolling_correlation(df, window: int, out_prefix: str):
    mods = _lazy_import()
    plt = mods["matplotlib.pyplot"]
    np = mods["numpy"]

    missing = ensure_columns(df, REQUIRED_SCATTER_COLS)
    if missing:
        _log.warning('visualize_dynamics.rolling.skipped_missing_required', missing=missing)
        return

    novelty = df["novelty"].astype(float)
    curiosity_col = "curiosity_after" if "curiosity_after" in df.columns else ("curiosity" if "curiosity" in df.columns else None)
    if curiosity_col is None:
        _log.warning('visualize_dynamics.rolling.no_curiosity_column')
        return
    curiosity = df[curiosity_col].astype(float)

    if window < 5:
        _log.info('visualize_dynamics.rolling.window_too_small', window=window, using=5)
        window = 5

    # Manual rolling correlation to avoid dependency on pandas rolling corr specifics
    corr_values = []
    indices = []
    for i in range(len(df)):
        if i + 1 < window:
            corr_values.append(float('nan'))
            indices.append(i)
            continue
        segment_n = novelty[i+1-window:i+1]
        segment_c = curiosity[i+1-window:i+1]
        if segment_n.std() == 0 or segment_c.std() == 0:
            corr = float('nan')
        else:
            corr = np.corrcoef(segment_n, segment_c)[0,1]
        corr_values.append(corr)
        indices.append(i)

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(indices, corr_values, label=f"Rolling corr (window={window})")
    ax.set_xlabel("Index")
    ax.set_ylabel("Correlation")
    ax.set_title("Rolling Correlation: Novelty vs Curiosity")
    ax.axhline(0, color='grey', linewidth=0.8)
    ax.legend()

    for ext in ("png", "svg"):
        out_path = f"{out_prefix}_rolling_corr.{ext}"
        fig.savefig(out_path, dpi=150)
    _log.info('visualize_dynamics.rolling.wrote', path=out_path)
    plt.close(fig)


def parse_args(argv: Optional[list[str]] = None):
    p = argparse.ArgumentParser(description="Visualize Ontogen novelty-curiosity dynamics")
    p.add_argument("--csv", default="logs/dynamics_full.csv", help="Path to dynamics_full.csv")
    p.add_argument("--window", type=int, default=50, help="Rolling correlation window size")
    p.add_argument("--out-prefix", default="outputs/dynamics", help="Output file prefix (directory will be created)")
    p.add_argument("--no-scatter", action="store_true", help="Skip scatter plot")
    p.add_argument("--no-corr", action="store_true", help="Skip rolling correlation plot")
    return p.parse_args(argv)


def main(argv: Optional[list[str]] = None):
    args = parse_args(argv)
    out_dir = os.path.dirname(args.out_prefix) or "."
    os.makedirs(out_dir, exist_ok=True)

    try:
        df = load_dataframe(args.csv)
    except Exception as e:  # pragma: no cover
        _log.error('visualize_dynamics.load.failed', error=str(e), csv=args.csv)
        return 2

    ensure_columns(df, OPTIONAL_BASE_COLS)

    if not args.no_scatter:
        scatter_plot(df, args.out_prefix)
    if not args.no_corr:
        rolling_correlation(df, args.window, args.out_prefix)

    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
