# Binary inspector for model stdout logs
# Scans logs/exp_*.txt in binary and searches for configured byte patterns.
import glob
import os

ROOT = os.path.dirname(os.path.dirname(__file__))
LOGS_DIR = os.path.join(ROOT, 'logs')

PATTERNS = [
    b'prefix-match',
    b'prefix match',
    b'prefix_match',
    b'Llama.generate',
    b'prefix-match hit',
    b'prefix-match-hit',
    b'prefix\x00match',
]

CONTEXT = 60


def scan_file(path):
    results = []
    with open(path, 'rb') as f:
        data = f.read()
    for pat in PATTERNS:
        start = 0
        count = 0
        while True:
            idx = data.find(pat, start)
            if idx == -1:
                break
            count += 1
            # extract surrounding bytes and try to decode as utf-8 (fallback to latin-1)
            s = max(0, idx - CONTEXT)
            e = min(len(data), idx + len(pat) + CONTEXT)
            snippet = data[s:e]
            try:
                text = snippet.decode('utf-8', errors='replace')
            except Exception:
                text = snippet.decode('latin-1', errors='replace')
            results.append({'pattern': pat.decode('latin-1', errors='replace'), 'index': idx, 'snippet': text})
            start = idx + len(pat)
        if count:
            # also include total count per pattern
            pass
    return results


def main():
    files = sorted(glob.glob(os.path.join(LOGS_DIR, 'exp_*.txt')))
    if not files:
        print('No exp_*.txt files found in logs/')
        return
    total = {}
    for p in files:
        print('\n==', os.path.basename(p), '==')
        res = scan_file(p)
        if not res:
            print('  No pattern matches found (binary level)')
            continue
        # aggregate counts
        counts = {}
        for r in res:
            counts[r['pattern']] = counts.get(r['pattern'], 0) + 1
        for pat, cnt in counts.items():
            print(f'  {pat}: {cnt}')
        # print up to 3 snippets
        for i, r in enumerate(res[:3]):
            print(f"  sample {i+1} @ {r['index']}: ...{r['snippet']}...")
    print('\nDone.')

if __name__ == '__main__':
    main()
