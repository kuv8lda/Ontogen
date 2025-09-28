from pathlib import Path
from itertools import islice

logdir = Path('logs')
files = [logdir / 'saiga_prefix_capture_debug.txt', logdir / 'saiga_prefix_capture_debug_always.txt', logdir / 'saiga_debug_started.txt']
for f in files:
    print('---', f, 'exists=', f.exists())
    if f.exists():
        try:
            txt = f.read_text(encoding='utf-8')
            lines = txt.splitlines()
            print('SIZE', len(lines), 'lines')
            for L in lines[-10:]:
                print(L)
        except Exception as e:
            print('READ FAILED', e)

# show last dynamic csv
csvs = sorted(logdir.glob('dynamic_test_*.csv'), key=lambda p: p.stat().st_mtime, reverse=True)
if csvs:
    p = csvs[0]
    print('\n--- CSV:', p)
    try:
        with p.open(encoding='utf-8') as f:
            for i, line in enumerate(islice(f, 0, 12)):
                print(i+1, line.rstrip('\n'))
    except Exception as e:
        print('CSV READ FAILED', e)
else:
    print('No dynamic CSVs found')
