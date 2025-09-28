import os
import csv
import statistics
import glob
import logging
try:  # попытка использовать общий bootstrap
    from src.core.logging_bootstrap import get_logger as _get_struct_logger  # type: ignore
    _log = _get_struct_logger()
except Exception:  # pragma: no cover
    _log = logging.getLogger('ontogen.aggregate_metrics')
try:
    import pandas as pd
except ImportError:
    pd = None
try:
    import matplotlib.pyplot as plt
except ImportError:
    plt = None
try:
    import plotly.express as px
    import plotly.graph_objects as go
except Exception:
    px = None
    go = None

METRICS_PATH = os.path.join(os.getcwd(), 'logs', 'metrics_detailed.csv')
FALLBACK_METRICS_PATH = os.path.join(os.getcwd(), 'logs', 'metrics.csv')
SUMMARY_PATH = os.path.join(os.getcwd(), 'logs', 'metrics_summary.txt')

def read_metrics_csv(path):
    with open(path, encoding='utf-8') as f:
        reader = csv.DictReader(f)
        return list(reader)


def load_metrics():
    # 1. Try metrics_detailed.csv
    merged = []
    if os.path.exists(METRICS_PATH):
        merged = read_metrics_csv(METRICS_PATH)
    # 2. Merge all dynamic_test_*.csv (by step/timestamp)
    test_csvs = sorted(glob.glob(os.path.join(os.getcwd(), 'logs', 'dynamic_test_*.csv')))
    for path in test_csvs:
        try:
            rows = read_metrics_csv(path)
            # merge: if step/timestamp already in merged, skip
            for r in rows:
                key = (r.get('step'), r.get('timestamp'))
                if not any((m.get('step'), m.get('timestamp')) == key for m in merged):
                    merged.append(r)
        except Exception:
            pass
    # 3. Fallback to metrics.csv if nothing else
    if not merged and os.path.exists(FALLBACK_METRICS_PATH):
        merged = read_metrics_csv(FALLBACK_METRICS_PATH)
    return merged


def detect_event_indices(metrics, surprise_key='surprise', prefix_key='prefix_match_count'):
    """Return dict with lists of indices: high_surprise and prefix_matches."""
    out = {'high_surprise': [], 'prefix_matches': []}
    # collect numeric surprises
    svals = []
    for i, row in enumerate(metrics):
        v = row.get(surprise_key)
        try:
            sv = float(v) if v not in (None, '', 'None') else None
        except Exception:
            sv = None
        svals.append(sv)
    # compute threshold: mean + 2*std or 95th percentile
    nums = [x for x in svals if x is not None]
    thr = None
    if nums:
        try:
            import math
            m = sum(nums)/len(nums)
            var = sum((x-m)**2 for x in nums)/len(nums)
            sd = math.sqrt(var)
            # Use mean + 1*sd to be less conservative on small samples
            thr = m + 1*sd
        except Exception:
            thr = None
    # fallback percentile 95
    if thr is None and nums:
        try:
            if pd is not None:
                thr = float(pd.Series(nums).quantile(0.95))
            else:
                nums_sorted = sorted(nums)
                idx = max(0, int(len(nums_sorted)*0.95)-1)
                thr = nums_sorted[idx]
        except Exception:
            thr = None

    for i, row in enumerate(metrics):
        # high surprise
        try:
            v = row.get(surprise_key)
            sv = float(v) if v not in (None, '', 'None') else None
            if sv is not None and thr is not None and sv >= thr:
                out['high_surprise'].append(i)
        except Exception:
            pass
        # prefix matches
        try:
            pv = row.get(prefix_key)
            if pv not in (None, '', 'None') and int(float(pv)) > 0:
                out['prefix_matches'].append(i)
        except Exception:
            pass
    return out

def aggregate(metrics):
    keys = ['novelty','sentiment','surprise','curiosity','valence','trust']
    summary = {}
    for k in keys:
        vals = [float(row[k]) for row in metrics if row.get(k) not in (None, '', 'None')]
        if vals:
            summary[k] = {
                'mean': round(statistics.mean(vals), 4),
                'median': round(statistics.median(vals), 4),
                'min': round(min(vals), 4),
                'max': round(max(vals), 4),
                'count': len(vals)
            }
        else:
            summary[k] = {'mean': None, 'median': None, 'min': None, 'max': None, 'count': 0}
    return summary


def rolling_aggregate(metrics, key='novelty', window=50):
    """Return list of rolling means for given key and window size."""
    vals = [float(row[key]) for row in metrics if row.get(key) not in (None, '', 'None')]
    if not vals:
        return []
    if pd is not None:
        s = pd.Series(vals)
        return s.rolling(window=window, min_periods=1).mean().tolist()
    # fallback
    out = []
    for i in range(len(vals)):
        start = max(0, i - window + 1)
        window_vals = vals[start:i+1]
        out.append(sum(window_vals) / len(window_vals))
    return out


def rolling_correlation(metrics, key_x='novelty', key_y='curiosity', window=100):
    """Compute rolling Pearson correlation between two keys."""
    if pd is None:
        # simple fallback compute using windowed lists
        x = [float(row[key_x]) for row in metrics if row.get(key_x) not in (None, '', 'None')]
        y = [float(row[key_y]) for row in metrics if row.get(key_y) not in (None, '', 'None')]
        if not x or not y:
            return []
        n = min(len(x), len(y))
        out = []
        for i in range(n):
            start = max(0, i - window + 1)
            xs = x[start:i+1]
            ys = y[start:i+1]
            if len(xs) < 2:
                out.append(0.0)
                continue
            try:
                import math
                mx = sum(xs)/len(xs)
                my = sum(ys)/len(ys)
                num = sum((a-mx)*(b-my) for a,b in zip(xs,ys))
                den = math.sqrt(sum((a-mx)**2 for a in xs) * sum((b-my)**2 for b in ys))
                out.append(num/den if den != 0 else 0.0)
            except Exception:
                out.append(0.0)
        return out
    # pandas path
    df = pd.DataFrame(metrics)
    df = df.replace({'': None, 'None': None}).dropna(subset=[key_x, key_y])
    df[key_x] = df[key_x].astype(float)
    df[key_y] = df[key_y].astype(float)
    return df[key_x].rolling(window=window, min_periods=2).corr(df[key_y]).fillna(0).tolist()

def save_summary(summary, path):
    with open(path, 'w', encoding='utf-8') as f:
        for k, v in summary.items():
            f.write(f"{k}: {v}\n")
    _log.info('metrics.summary.saved', path=path)

def plot_metrics(metrics):
    os.makedirs(os.path.join(os.getcwd(), 'logs'), exist_ok=True)
    keys = ['novelty','sentiment','surprise','curiosity']
    events = detect_event_indices(metrics)
    # static matplotlib plots
    if plt:
        for k in keys:
            vals = [float(row[k]) for row in metrics if row.get(k) not in (None, '', 'None')]
            if not vals:
                continue
            plt.figure()
            plt.plot(vals, label=k)
            r = rolling_aggregate(metrics, key=k, window=50)
            if r:
                plt.plot(r, label=f'{k}_rolling')
            try:
                if k == 'surprise' and events.get('high_surprise'):
                    ys = [vals[i] if i < len(vals) else None for i in events.get('high_surprise')]
                    xs = events.get('high_surprise')
                    plt.scatter(xs, ys, marker='x', color='red', label='high_surprise')
                if events.get('prefix_matches') and k in ('novelty','surprise'):
                    xs = events.get('prefix_matches')
                    ys = [vals[i] if i < len(vals) else None for i in xs]
                    plt.scatter(xs, ys, marker='o', facecolors='none', edgecolors='orange', label='prefix_match')
            except Exception:
                pass
            plt.title(f"{k} over time")
            plt.xlabel('step')
            plt.ylabel(k)
            plt.legend()
            out_path = os.path.join(os.getcwd(), 'logs', f'{k}_plot.png')
            plt.savefig(out_path)
            plt.close()
            _log.info('metrics.plot.saved', metric=k, path=out_path)
    else:
        _log.warning('metrics.plot.static_skipped_matplotlib_missing')

    # interactive plotly visualization
    if px and go:
        try:
            df = None
            if pd:
                df = pd.DataFrame(metrics)
            else:
                import json
                df = pd.DataFrame(metrics) if pd else None
            if df is not None:
                # ensure numeric
                for k in keys:
                    if k in df.columns:
                        df[k] = pd.to_numeric(df[k], errors='coerce')
                fig = px.line(df, y=keys, title='Metrics over time')
                # add markers for events with hover
                try:
                    ev = detect_event_indices(metrics)
                    # high_surprise markers
                    for idx in ev.get('high_surprise', []):
                        row = metrics[idx] if idx < len(metrics) else {}
                        hover = f"High surprise: {row.get('surprise','')}<br>Reason: {row.get('surprise_reason','')}<br>Prefix: {row.get('prefix_snippet','')[:120]}<br>GenParams: {row.get('gen_params','')[:120]}"
                        fig.add_scatter(x=[idx], y=[row.get('surprise','')], mode='markers', marker=dict(color='red', size=12, symbol='x'), name='high_surprise', hovertext=[hover], hoverinfo='text')
                    # prefix-match markers
                    for idx in ev.get('prefix_matches', []):
                        row = metrics[idx] if idx < len(metrics) else {}
                        hover = f"Prefix-match: {row.get('prefix_match_count','')}<br>Snippet: {row.get('prefix_snippet','')[:120]}<br>GenParams: {row.get('gen_params','')[:120]}"
                        fig.add_scatter(x=[idx], y=[row.get('surprise','')], mode='markers', marker=dict(color='orange', size=10, symbol='circle-open'), name='prefix_match', hovertext=[hover], hoverinfo='text')
                except Exception:
                    pass
                html_path = os.path.join(os.getcwd(), 'logs', 'metrics_interactive.html')
                fig.write_html(html_path)
                _log.info('metrics.plot.interactive_saved', path=html_path)
        except Exception as e:
            _log.warning('metrics.plot.interactive_failed', error=str(e))
    else:
        # Friendly, actionable message for missing optional deps
        _log.info('metrics.plot.interactive_skipped_missing_deps', hint='pip install plotly pandas')
        # Create a minimal HTML fallback that references generated PNGs and the summary
        try:
            html_path = os.path.join(os.getcwd(), 'logs', 'metrics_interactive.html')
            png_files = []
            for k in keys:
                p = os.path.join(os.getcwd(), 'logs', f'{k}_plot.png')
                if os.path.exists(p):
                    png_files.append((k, os.path.basename(p)))
            with open(html_path, 'w', encoding='utf-8') as hf:
                hf.write('<!doctype html>\n<html><head><meta charset="utf-8"><title>Metrics (PNG fallback)</title></head><body>')
                hf.write('<h1>Metrics (static PNG fallback)</h1>')
                hf.write('<p>Interactive Plotly visualization was skipped because optional packages are not installed.</p>')
                hf.write('<p>Install with: <code>pip install plotly pandas</code></p>')
                if os.path.exists(SUMMARY_PATH):
                    hf.write(f'<h2>Summary</h2><pre>')
                    try:
                        with open(SUMMARY_PATH, encoding='utf-8') as sf:
                            hf.write(sf.read())
                    except Exception:
                        hf.write('Unable to read summary file')
                    hf.write('</pre>')
                if png_files:
                    hf.write('<h2>Plots</h2>')
                    for name, fname in png_files:
                        hf.write(f'<h3>{name}</h3>')
                        hf.write(f'<img src="{fname}" style="max-width:100%;height:auto;display:block;margin-bottom:20px;">')
                else:
                    hf.write('<p>No PNG plots were generated.</p>')
                hf.write('</body></html>')
            _log.info('metrics.plot.html_fallback_written', path=html_path)
        except Exception as e:
            _log.error('metrics.plot.html_fallback_failed', error=str(e))

def main():
    if not os.path.exists(METRICS_PATH):
        _log.warning('metrics.file.not_found', path=METRICS_PATH)
        return
    metrics = read_metrics_csv(METRICS_PATH)
    summary = aggregate(metrics)
    save_summary(summary, SUMMARY_PATH)
    plot_metrics(metrics)

if __name__ == '__main__':
    main()
