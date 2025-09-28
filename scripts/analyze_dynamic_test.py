# analyze_dynamic_test.py
# Анализ CSV, генерация сводки, графиков и топ-кейсов

import os
import glob
import json
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(__file__))
LOGS_DIR = os.path.join(ROOT, 'logs')


def find_latest_dynamic_csv():
    pattern = os.path.join(LOGS_DIR, 'dynamic_test_*.csv')
    files = glob.glob(pattern)
    if not files:
        raise FileNotFoundError('No dynamic_test_*.csv in logs')
    files.sort(key=os.path.getmtime, reverse=True)
    return files[0]


def ensure_dir(path):
    os.makedirs(path, exist_ok=True)
    return path


def summarize_series(s):
    return {
        'count': int(s.count()),
        'mean': float(s.mean()),
        'min': float(s.min()),
        'max': float(s.max()),
        'std': float(s.std()) if s.count() > 1 else 0.0,
    }


def main():
    csv_path = find_latest_dynamic_csv()
    print('Using CSV:', csv_path)

    df = pd.read_csv(csv_path, parse_dates=['timestamp'])
    # normalize column names
    df.columns = [c.strip() for c in df.columns]

    # numeric cast for generation params if needed
    for col in ['gen_temperature', 'gen_top_p', 'gen_top_k', 'gen_max_new_tokens', 'gen_repeat_penalty']:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

    # ensure numeric state columns
    state_cols = [
        ('arousal_before', 'arousal_after'),
        ('trust_before', 'trust_after'),
        ('valence_before', 'valence_after'),
        ('curiosity_before', 'curiosity_after')
    ]

    for b,a in state_cols:
        df[b] = pd.to_numeric(df.get(b), errors='coerce')
        df[a] = pd.to_numeric(df.get(a), errors='coerce')
        df[f'{a}_delta'] = df[a] - df[b]
        df[f'abs_{a}_delta'] = df[f'{a}_delta'].abs()

    # Summary metrics
    summary = {'csv': os.path.basename(csv_path), 'rows': int(len(df)), 'generated': datetime.now(timezone.utc).isoformat()}
    stats = {}
    for b,a in state_cols:
        stats[f'{a}'] = {
            'before': summarize_series(df[b]),
            'after': summarize_series(df[a]),
            'delta': summarize_series(df[f'{a}_delta'])
        }
    summary['state_stats'] = stats

    # novelty, sentiment, prefix_match_count summaries (if present)
    if 'novelty' in df.columns:
        nov = pd.to_numeric(df['novelty'], errors='coerce')
        summary['novelty'] = {
            'count': int(nov.count()),
            'mean': None if nov.count() == 0 else float(nov.mean()),
            'median': None if nov.count() == 0 else float(nov.median()),
            'min': None if nov.count() == 0 else float(nov.min()),
            'max': None if nov.count() == 0 else float(nov.max())
        }

    if 'sentiment' in df.columns:
        s = pd.to_numeric(df['sentiment'], errors='coerce')
        summary['sentiment'] = {
            'count': int(s.count()),
            'mean': None if s.count() == 0 else float(s.mean()),
            'median': None if s.count() == 0 else float(s.median()),
            'min': None if s.count() == 0 else float(s.min()),
            'max': None if s.count() == 0 else float(s.max())
        }

    if 'prefix_match_count' in df.columns:
        pmc = pd.to_numeric(df['prefix_match_count'], errors='coerce')
        summary['prefix_match_count'] = {
            'count': int(pmc.count()),
            'mean': None if pmc.count() == 0 else float(pmc.mean()),
            'median': None if pmc.count() == 0 else float(pmc.median()),
            'min': None if pmc.count() == 0 else float(pmc.min()),
            'max': None if pmc.count() == 0 else float(pmc.max())
        }

    # Rolling windows and percentiles for novelty/sentiment
    # add rolling mean/median columns (windows 5 and 20) and percentiles to dataframe
    try:
        if 'novelty' in df.columns:
            df['novelty'] = pd.to_numeric(df['novelty'], errors='coerce')
            for w in (5, 20):
                df[f'novelty_roll_mean_{w}'] = df['novelty'].rolling(window=w, min_periods=1).mean()
                df[f'novelty_roll_median_{w}'] = df['novelty'].rolling(window=w, min_periods=1).median()
            # percentiles across whole series
            nov = df['novelty'].dropna()
            if not nov.empty:
                summary.setdefault('novelty', {})
                summary['novelty'].update({
                    'p25': float(nov.quantile(0.25)),
                    'p75': float(nov.quantile(0.75)),
                    'p90': float(nov.quantile(0.90))
                })

        if 'sentiment' in df.columns:
            df['sentiment'] = pd.to_numeric(df['sentiment'], errors='coerce')
            for w in (5, 20):
                df[f'sentiment_roll_mean_{w}'] = df['sentiment'].rolling(window=w, min_periods=1).mean()
                df[f'sentiment_roll_median_{w}'] = df['sentiment'].rolling(window=w, min_periods=1).median()
            svals = df['sentiment'].dropna()
            if not svals.empty:
                summary.setdefault('sentiment', {})
                summary['sentiment'].update({
                    'p25': float(svals.quantile(0.25)),
                    'p75': float(svals.quantile(0.75)),
                    'p90': float(svals.quantile(0.90))
                })
    except Exception:
        # Non-critical: continue even if rolling stats fail
        pass

    # correlation: arousal_after vs gen_temperature
    if 'gen_temperature' in df.columns:
        cor = df['arousal_after'].corr(df['gen_temperature'])
        summary['correlation'] = {'arousal_after__gen_temperature': None if pd.isna(cor) else float(cor)}
    else:
        summary['correlation'] = {}

    # simple trend: slope of arousal_after over step (linear fit)
    try:
        x = df['step'].astype(float)
        y = df['arousal_after'].astype(float)
        if len(x.dropna()) >= 2:
            coef = pd.Series(y).ffill().values
            # linear fit
            slope = ((x - x.mean()) * (y - y.mean())).sum() / ((x - x.mean())**2).sum()
            summary['trend'] = {'arousal_after_slope_per_step': float(slope)}
        else:
            summary['trend'] = {'arousal_after_slope_per_step': None}
    except Exception:
        summary['trend'] = {'arousal_after_slope_per_step': None}

    # create output dir
    out_dir = ensure_dir(os.path.join(LOGS_DIR, 'analysis_' + datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')))

    # save summary JSON
    summary_path = os.path.join(out_dir, 'summary.json')
    with open(summary_path, 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print('Saved summary to', summary_path)

    # Boxplots for novelty, sentiment, prefix_match_count (if present)
    try:
        if 'novelty' in df.columns:
            plt.figure(figsize=(6,4))
            plt.boxplot(df['novelty'].dropna())
            plt.title('Novelty distribution')
            plt.ylabel('novelty')
            bp1 = os.path.join(out_dir, 'novelty_boxplot.png')
            plt.savefig(bp1, bbox_inches='tight')
            plt.close()
            print('Saved novelty boxplot to', bp1)

        if 'sentiment' in df.columns:
            plt.figure(figsize=(6,4))
            plt.boxplot(df['sentiment'].dropna())
            plt.title('Sentiment distribution')
            plt.ylabel('sentiment')
            bp2 = os.path.join(out_dir, 'sentiment_boxplot.png')
            plt.savefig(bp2, bbox_inches='tight')
            plt.close()
            print('Saved sentiment boxplot to', bp2)

        if 'prefix_match_count' in df.columns:
            plt.figure(figsize=(6,4))
            plt.boxplot(pd.to_numeric(df['prefix_match_count'], errors='coerce').dropna())
            plt.title('Prefix-match count distribution')
            plt.ylabel('prefix_match_count')
            bp3 = os.path.join(out_dir, 'prefix_match_count_boxplot.png')
            plt.savefig(bp3, bbox_inches='tight')
            plt.close()
            print('Saved prefix_match_count boxplot to', bp3)
    except Exception:
        pass
    # Scatter: response_len vs prefix_match_count
    if 'prefix_match_count' in df.columns:
        try:
            pmc = pd.to_numeric(df['prefix_match_count'], errors='coerce')
            resp_len = df['response'].apply(lambda x: len(str(x)) if pd.notna(x) else 0)
            plt.figure(figsize=(6,6))
            plt.scatter(pmc, resp_len)
            plt.xlabel('prefix_match_count')
            plt.ylabel('response_len')
            plt.title('Response length vs prefix-match count')
            scatter_path = os.path.join(out_dir, 'response_len_vs_prefix_match_count.png')
            plt.savefig(scatter_path, bbox_inches='tight')
            plt.close()
            print('Saved scatter plot to', scatter_path)
        except Exception:
            pass
    # Correlation: prefix_match_count vs response_len, novelty, gen_temperature
    try:
        if 'prefix_match_count' in df.columns:
            pmc = pd.to_numeric(df['prefix_match_count'], errors='coerce')
            resp_len = df['response'].apply(lambda x: len(str(x)) if pd.notna(x) else 0)
            summary['correlation']['prefix_match_count__response_len'] = float(pmc.corr(resp_len)) if pmc.count() > 1 else None
            if 'novelty' in df.columns:
                nov = pd.to_numeric(df['novelty'], errors='coerce')
                summary['correlation']['prefix_match_count__novelty'] = float(pmc.corr(nov)) if pmc.count() > 1 else None
            if 'gen_temperature' in df.columns:
                gen_temp = pd.to_numeric(df['gen_temperature'], errors='coerce')
                summary['correlation']['prefix_match_count__gen_temperature'] = float(pmc.corr(gen_temp)) if pmc.count() > 1 else None
    except Exception:
        pass

    # Top N cases by abs_arousal_after_delta
    top_n = 3
    if f'abs_arousal_after_delta' in df.columns:
        top = df.sort_values(by='abs_arousal_after_delta', ascending=False).head(top_n)
    else:
        top = df.head(top_n)

    # Also include top positive / negative responses by sentiment if available
    top_cases_path = os.path.join(out_dir, 'top_cases.csv')
    top.to_csv(top_cases_path, index=False)
    print('Saved top cases to', top_cases_path)

    if 'sentiment' in df.columns:
        pos = df.sort_values(by='sentiment', ascending=False).head(top_n)
        neg = df.sort_values(by='sentiment', ascending=True).head(top_n)
        pos_path = os.path.join(out_dir, 'top_positive_sentiment.csv')
        neg_path = os.path.join(out_dir, 'top_negative_sentiment.csv')
        pos.to_csv(pos_path, index=False)
        neg.to_csv(neg_path, index=False)
        print('Saved top positive/negative sentiment cases to', pos_path, 'and', neg_path)

    # Plots: time series for states
    plt.figure(figsize=(10,6))
    for label in ['arousal_after', 'trust_after', 'valence_after', 'curiosity_after']:
        if label in df.columns:
            plt.plot(df['step'], df[label], marker='o', label=label)
    plt.xlabel('step')
    plt.ylabel('value')
    plt.title('Internal state over steps')
    plt.legend()
    plt.grid(True)
    ts_plot = os.path.join(out_dir, 'states_timeseries.png')
    plt.savefig(ts_plot, bbox_inches='tight')
    plt.close()
    print('Saved time series plot to', ts_plot)

    # Scatter: arousal_after vs gen_temperature
    if 'gen_temperature' in df.columns and df['gen_temperature'].notna().any():
        import numpy as np
        plt.figure(figsize=(6,6))
        plt.scatter(df['gen_temperature'], df['arousal_after'])
        # fit line
        if df['gen_temperature'].count() >= 2:
            m,b = np.polyfit(df['gen_temperature'].ffill(), df['arousal_after'].ffill(), 1)
            xs = pd.Series([df['gen_temperature'].min(), df['gen_temperature'].max()])
            plt.plot(xs, m*xs + b, color='red', linestyle='--')
        plt.xlabel('gen_temperature')
        plt.ylabel('arousal_after')
        plt.title('Arousal vs gen_temperature')
        scatter_path = os.path.join(out_dir, 'arousal_vs_gen_temp.png')
        plt.savefig(scatter_path, bbox_inches='tight')
        plt.close()
        print('Saved scatter plot to', scatter_path)

    # Save annotated CSV with computed deltas
    annotated_path = os.path.join(out_dir, 'annotated.csv')
    df.to_csv(annotated_path, index=False)
    print('Saved annotated CSV to', annotated_path)

    # novely_source breakdown
    try:
        if 'novelty_source' in df.columns:
            counts = df['novelty_source'].fillna('none').value_counts().to_dict()
            summary['novelty_source_counts'] = counts
            # average novelty by source
            avg_by_source = {}
            for src, grp in df.groupby(df['novelty_source'].fillna('none')):
                try:
                    avg_by_source[src] = float(pd.to_numeric(grp['novelty'], errors='coerce').mean())
                except Exception:
                    avg_by_source[src] = None
            summary['novelty_by_source_mean'] = avg_by_source
            # save updated summary
            with open(summary_path, 'w', encoding='utf-8') as f:
                json.dump(summary, f, indent=2, ensure_ascii=False)
            print('Updated summary with novelty_source stats')
            # also save a small barplot of novelty_source counts
            try:
                plt.figure(figsize=(6,4))
                pd.Series(counts).sort_values(ascending=False).plot(kind='bar')
                plt.title('Novelty source counts')
                plt.ylabel('count')
                plt.xlabel('novelty_source')
                nov_src_path = os.path.join(out_dir, 'novelty_source_counts.png')
                plt.savefig(nov_src_path, bbox_inches='tight')
                plt.close()
                print('Saved novelty_source barplot to', nov_src_path)
            except Exception:
                pass
    except Exception:
        pass

    print('\nDONE. Artifacts in', out_dir)


if __name__ == '__main__':
    main()
