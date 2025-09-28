from pathlib import Path
import re
import shutil

logs = Path('logs')
exp_logs = sorted(list(logs.glob('exp_*')))
csvs = sorted(list(logs.glob('dynamic_test_*_with_prefix.csv')))

# extract timestamp from names like exp_A_20250902_195556 and dynamic_test_20250902_195859_with_prefix.csv
re_exp = re.compile(r'exp_[A-Z]_(\d{8}_\d{6})')
re_csv = re.compile(r'dynamic_test_(\d{8}_\d{6})_with_prefix.csv')

# build map csv_ts -> csv path
csv_map = {re_csv.search(p.name).group(1): p for p in csvs if re_csv.search(p.name)}

for exp in exp_logs:
    m = re_exp.search(exp.name)
    if not m:
        continue
    ts = m.group(1)
    # find csv with nearest timestamp by numeric difference
    candidates = list(csv_map.items())
    if not candidates:
        continue
    # choose csv with minimal absolute diff
    def diff(a,b):
        from datetime import datetime
        fa = datetime.strptime(a,'%Y%m%d_%H%M%S')
        fb = datetime.strptime(b,'%Y%m%d_%H%M%S')
        return abs((fa-fb).total_seconds())
    best = min(candidates, key=lambda it: diff(it[0], ts))
    csv_path = best[1]
    print(f"Exp {exp.name} -> CSV {csv_path.name}")
    # find latest analysis dir
    analysis_dirs = sorted(list(logs.glob('analysis_*')))
    if not analysis_dirs:
        continue
    latest_analysis = analysis_dirs[-1]
    dest = exp/'analysis'
    dest.mkdir(exist_ok=True)
    for f in latest_analysis.iterdir():
        if f.is_file():
            shutil.copy2(f, dest/f.name)
    # also copy the csv itself
    shutil.copy2(csv_path, exp/csv_path.name)
    # also copy prefix_events if exists (best-effort)
    pe = exp/'stdout.log.prefix_events.json'
    if pe.exists():
        try:
            shutil.copy2(pe, exp/pe.name)
        except PermissionError as e:
            print(f"Warning: could not copy {pe} (busy): {e}")
        except Exception as e:
            print(f"Warning: failed to copy {pe}: {e}")
    print(f"Copied analysis -> {dest}")
