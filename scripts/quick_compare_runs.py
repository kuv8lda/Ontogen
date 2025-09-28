import csv
import glob
import os

LOG_DIR = os.path.join(os.path.dirname(__file__), '..', 'logs')
# find relevant CSVs created around the recent runs (filter by date pattern)
csvs = sorted(glob.glob(os.path.join(LOG_DIR, 'dynamic_test_20250901_20*.csv')))
# we expect two recent CSVs; take the last two
csvs = csvs[-2:]
stdout_files = {
    'B': os.path.join(LOG_DIR, 'exp_B_stdout.txt'),
    'C': os.path.join(LOG_DIR, 'exp_C_stdout.txt')
}

results = {}
for path in csvs:
    key = os.path.basename(path)
    rows = []
    with open(path, newline='', encoding='utf-8', errors='replace') as fh:
        reader = csv.DictReader(fh)
        for r in reader:
            rows.append(r)
    if not rows:
        continue
    # metrics
    steps = len(rows)
    retrieved_counts = [len(r['retrieved_ids'].split(';')) if r.get('retrieved_ids') else 0 for r in rows]
    avg_retrieved = sum(retrieved_counts) / steps
    resp_lens = [len((r.get('response') or '')) for r in rows]
    avg_resp_len = sum(resp_lens) / steps
    sample_responses = [r.get('response','') for r in rows[:5]]
    results[key] = {
        'path': path,
        'steps': steps,
        'avg_retrieved': avg_retrieved,
        'avg_resp_len': avg_resp_len,
        'sample_responses': sample_responses,
        'rows': rows
    }

# count prefix-match in stdout files
stdout_stats = {}
for label, fpath in stdout_files.items():
    try:
        with open(fpath, 'r', encoding='utf-8', errors='replace') as fh:
            text = fh.read()
    except FileNotFoundError:
        text = ''
    cnt_prefix = text.count('prefix-match') + text.count('prefix match') + text.count('Llama.generate')
    stdout_stats[label] = {
        'path': fpath,
        'prefix_like_count': cnt_prefix,
        'size_bytes': len(text)
    }

# print report
print('Quick comparison report')
print('CSV files found:')
for k,v in results.items():
    print(f"- {os.path.basename(v['path'])}: steps={v['steps']} avg_retrieved={v['avg_retrieved']:.2f} avg_resp_len={v['avg_resp_len']:.1f}")

for k,v in results.items():
    print('\nSample responses from %s:' % os.path.basename(v['path']))
    for i, r in enumerate(v['sample_responses'], start=1):
        print(f" {i}. {r}")

print('\nStdout prefix-match like counts:')
for label, st in stdout_stats.items():
    print(f" {label}: file={os.path.basename(st['path'])} prefix_like_count={st['prefix_like_count']} size={st['size_bytes']} bytes")

# Save a small JSON summary next to logs
import json
summary = {'csvs': list(results.keys()), 'results': {os.path.basename(v['path']): {'steps':v['steps'],'avg_retrieved':v['avg_retrieved'],'avg_resp_len':v['avg_resp_len']} for v in results.values()}, 'stdout': stdout_stats}
with open(os.path.join(LOG_DIR, 'quick_compare_summary.json'), 'w', encoding='utf-8') as fh:
    json.dump(summary, fh, ensure_ascii=False, indent=2)

print('\nWrote summary to', os.path.join(LOG_DIR, 'quick_compare_summary.json'))
