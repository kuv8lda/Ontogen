import os
import glob
import json
import re
from datetime import datetime, timezone
import pandas as pd
import matplotlib.pyplot as plt

LOG_DIR = os.path.join(os.path.dirname(__file__), '..', 'logs')
OUT_DIR = os.path.join(LOG_DIR, f'analysis_{datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")}')
os.makedirs(OUT_DIR, exist_ok=True)

stdout_files = {
    'B': os.path.join(LOG_DIR, 'exp_B_stdout.txt'),
    'C': os.path.join(LOG_DIR, 'exp_C_stdout.txt')
}

# 1) Byte-aware search for prefix-match-like tokens in stdout
stdout_summary = {}
pattern = re.compile(rb'prefix[- ]?match|Llama\.generate', flags=re.IGNORECASE)
for label, path in stdout_files.items():
    entry = {'path': path, 'size': None, 'matches': 0}
    try:
        with open(path, 'rb') as fh:
            data = fh.read()
            entry['size'] = len(data)
            entry['matches'] = len(pattern.findall(data))
            # Also capture sample contexts (first 5 matches with +/-40 bytes)
            contexts = []
            for m in pattern.finditer(data):
                start = max(0, m.start()-40)
                end = min(len(data), m.end()+40)
                snippet = data[start:end]
                try:
                    contexts.append(snippet.decode('utf-8', errors='replace'))
                except Exception:
                    contexts.append(str(snippet))
                if len(contexts) >= 5:
                    break
            entry['contexts'] = contexts
    except FileNotFoundError:
        entry['error'] = 'missing'
    stdout_summary[label] = entry

# 2) Load the two most recent dynamic_test CSVs and compute stats
csv_paths = sorted(glob.glob(os.path.join(LOG_DIR, 'dynamic_test_20250901_20*.csv')))
# take last two
csv_paths = csv_paths[-2:]
csv_stats = {}
for path in csv_paths:
    fname = os.path.basename(path)
    df = pd.read_csv(path)
    # normalize retrieved_ids count
    df['retrieved_count'] = df['retrieved_ids'].fillna('').apply(lambda s: 0 if s == '' else len(str(s).split(';')))
    df['response_len'] = df['response'].fillna('').apply(len)
    stats = {
        'steps': len(df),
        'avg_retrieved': float(df['retrieved_count'].mean()),
        'avg_response_len': float(df['response_len'].mean()),
        'novelty_mean': float(df['novelty'].astype(float).mean()),
        'novelty_median': float(df['novelty'].astype(float).median()),
        'sentiment_mean': float(df['sentiment'].astype(float).mean()),
    }
    # plots
    try:
        plt.figure()
        df['retrieved_count'].plot(kind='hist', bins=range(0,6), title=f'Retrieved count distribution: {fname}')
        plt.xlabel('retrieved_count')
        plt.savefig(os.path.join(OUT_DIR, f'{fname}_retrieved_hist.png'))
        plt.close()

        plt.figure()
        df['response_len'].plot(kind='box', title=f'Response length boxplot: {fname}')
        plt.savefig(os.path.join(OUT_DIR, f'{fname}_response_len_box.png'))
        plt.close()

        plt.figure()
        df['novelty'].astype(float).plot(kind='hist', bins=20, title=f'Novelty histogram: {fname}')
        plt.savefig(os.path.join(OUT_DIR, f'{fname}_novelty_hist.png'))
        plt.close()
    except Exception as e:
        stats['plot_error'] = str(e)

    csv_stats[fname] = stats
    # save sample responses
    csv_stats[fname]['sample_responses'] = df['response'].fillna('').tolist()[:10]

# write summary
summary = {'stdout_summary': stdout_summary, 'csv_stats': csv_stats}
with open(os.path.join(OUT_DIR, 'deep_analysis_summary.json'), 'w', encoding='utf-8') as fh:
    json.dump(summary, fh, ensure_ascii=False, indent=2)

print('Wrote deep analysis to', OUT_DIR)
print(json.dumps(summary, ensure_ascii=False, indent=2))
