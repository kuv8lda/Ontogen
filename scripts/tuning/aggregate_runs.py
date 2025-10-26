"""
Aggregate per-run CSVs produced by parameter_sweep.py into a single long CSV and
produce summary visualizations (interactive HTML via plotly and PNG fallback).
"""
import os, glob
from src.core.logging_bootstrap import get_logger

_log = get_logger()
import pandas as pd
import plotly.express as px
import matplotlib.pyplot as plt
import numpy as np
from collections import defaultdict

ROOT = os.path.abspath(os.getcwd())
RUN_DIR = os.path.join(ROOT, 'logs', 'tuning', 'runs')
OUT_DIR = os.path.join(ROOT, 'logs', 'tuning')
os.makedirs(OUT_DIR, exist_ok=True)

files = glob.glob(os.path.join(RUN_DIR, '*.csv'))
if not files:
    _log.warning('tuning.aggregate.no_files', run_dir=RUN_DIR)
    raise SystemExit(0)

dfs = []
for f in files:
    try:
        df = pd.read_csv(f)
        # recover params from filename if present
        basename = os.path.basename(f)
        parts = basename.replace('.csv', '').split('_')
        meta = {}
        for p in parts:
            if p.startswith('div'):
                meta['surprise_divisor'] = float(p.replace('div',''))
            if p.startswith('sg'):
                meta['surprise_gain'] = float(p.replace('sg',''))
            if p.startswith('ng'):
                meta['novelty_gain'] = float(p.replace('ng',''))
            if p.startswith('vg'):
                meta['valence_gain'] = float(p.replace('vg',''))
        for k,v in meta.items():
            df[k] = v
        dfs.append(df)
    except Exception as e:
        _log.warning('tuning.aggregate.read_failed', file=f, error=str(e))

long = pd.concat(dfs, ignore_index=True)
agg_path = os.path.join(OUT_DIR, 'aggregate_long.csv')
long.to_csv(agg_path, index=False)
_log.info('tuning.aggregate.long_csv.saved', path=agg_path, rows=len(long))

# Add rolling-window stats per run: compute rolling mean of arousal/curiosity per (run identification)
# We expect per-run files to include 'step' column. Create a run_id by param tuple and filename grouping.
long['run_id'] = long.apply(lambda r: f"div{r.get('surprise_divisor')}_sg{r.get('surprise_gain')}_ng{r.get('novelty_gain')}_vg{r.get('valence_gain')}", axis=1)

# Compute per-run rolling stats (window sizes: 2,3)
rolling_rows = []
for rid, g in long.groupby('run_id'):
    g_sorted = g.sort_values('step') if 'step' in g.columns else g
    for w in (2, 3):
        cols = {}
        if 'arousal' in g_sorted.columns:
            cols[f'arousal_roll_mean_w{w}'] = g_sorted['arousal'].rolling(window=w, min_periods=1).mean().tolist()
        if 'curiosity' in g_sorted.columns:
            cols[f'curiosity_roll_mean_w{w}'] = g_sorted['curiosity'].rolling(window=w, min_periods=1).mean().tolist()
        # store by step
        for i, step in enumerate(g_sorted['step'] if 'step' in g_sorted.columns else range(len(g_sorted))):
            rec = {
                'run_id': rid,
                'step': int(step)
            }
            for k, v in cols.items():
                rec[k] = v[i]
            rolling_rows.append(rec)

rolling_df = pd.DataFrame(rolling_rows)
rolling_out = os.path.join(OUT_DIR, 'aggregate_rolling.csv')
rolling_df.to_csv(rolling_out, index=False)
_log.info('tuning.aggregate.rolling_csv.saved', path=rolling_out, rows=len(rolling_df))

# Simple aggregation: mean arousal at final step (step max) per grid cell
# Include new parameters if present (T-P2-024)
agg_cols = ['surprise_divisor','surprise_gain','novelty_gain','valence_gain']
if 'semantic_alpha' in long.columns:
    agg_cols.append('semantic_alpha')
if 'emotion_decay_fast' in long.columns:
    agg_cols.append('emotion_decay_fast')
if 'mood_decay_slow' in long.columns:
    agg_cols.append('mood_decay_slow')
if 'trust_sat_cap' in long.columns:
    agg_cols.append('trust_sat_cap')
if 'valence_sat_cap' in long.columns:
    agg_cols.append('valence_sat_cap')

final = long.groupby(agg_cols).agg({'arousal':'mean','curiosity':'mean','trust':'mean','valence':'mean'}).reset_index()

# interactive heatmap: surprise_divisor x surprise_gain -> arousal
try:
    fig = px.density_heatmap(final, x='surprise_divisor', y='surprise_gain', z='arousal', nbinsx=20, nbinsy=20, title='Mean final arousal')
    out_html = os.path.join(OUT_DIR, 'aggregate_arousal_heatmap.html')
    fig.write_html(out_html, include_plotlyjs='cdn')
    _log.info('tuning.aggregate.heatmap.html_saved', path=out_html)
    
    # Additional plots for new parameters (T-P2-024)
    if 'semantic_alpha' in final.columns:
        fig_alpha = px.scatter(final, x='semantic_alpha', y='curiosity', color='arousal', 
                              title='Semantic Alpha vs Curiosity')
        fig_alpha.write_html(os.path.join(OUT_DIR, 'aggregate_semantic_alpha.html'), include_plotlyjs='cdn')
    
    if 'trust_sat_cap' in final.columns and 'trust' in final.columns:
        fig_trust = px.scatter(final, x='trust_sat_cap', y='trust', color='arousal',
                              title='Trust Saturation Cap vs Final Trust')
        fig_trust.write_html(os.path.join(OUT_DIR, 'aggregate_trust_cap.html'), include_plotlyjs='cdn')
    # Scatter novelty vs curiosity (mean per grid cell)
    try:
        scatter = px.scatter(final, x='novelty_gain', y='curiosity', color='arousal', size='surprise_gain', title='Novelty gain vs curiosity (mean)')
        scatter_html = os.path.join(OUT_DIR, 'aggregate_novelty_curiosity_scatter.html')
        scatter.write_html(scatter_html, include_plotlyjs='cdn')
        _log.info('tuning.aggregate.scatter.html_saved', path=scatter_html)
    except Exception:
        _log.debug('tuning.aggregate.scatter.plot_failed')
except Exception as e:
    _log.warning('tuning.aggregate.plotly_failed', error=str(e))
    try:
        pivot = final.pivot_table(index='surprise_gain', columns='surprise_divisor', values='arousal')
        plt.figure(figsize=(8,6))
        plt.imshow(pivot, aspect='auto', origin='lower')
        plt.colorbar(label='mean arousal')
        plt.xlabel('surprise_divisor')
        plt.ylabel('surprise_gain')
        png = os.path.join(OUT_DIR, 'aggregate_arousal_heatmap.png')
        plt.savefig(png)
        _log.info('tuning.aggregate.heatmap.png_saved', path=png)
        # Also try a scatter PNG fallback for novelty vs curiosity
        try:
            plt.figure()
            plt.scatter(final['novelty_gain'], final['curiosity'], c=final['arousal'], cmap='viridis', s=50)
            plt.colorbar(label='mean arousal')
            plt.xlabel('novelty_gain')
            plt.ylabel('curiosity (mean)')
            scatter_png = os.path.join(OUT_DIR, 'aggregate_novelty_curiosity_scatter.png')
            plt.savefig(scatter_png)
            _log.info('tuning.aggregate.scatter.png_saved', path=scatter_png)
        except Exception:
            pass
    except Exception as e2:
        _log.error('tuning.aggregate.matplotlib_failed', error=str(e2))
