"""Parse exp_*.txt logs and count Llama prefix-match occurrences per step.
Produces logs/prefix_match_summary_<timestamp>.json with structure {filename: [{step:int, count:int, snippets:[...]}]}
"""
import glob
import os
import re
import json
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(__file__))
LOGS = os.path.join(ROOT, 'logs')

STEP_RE = re.compile(r'^--- STEP\s+(\d+)\s+---')
PREFIX_RE = re.compile(r'prefix[- ]match', re.IGNORECASE)
LLAMA_RE = re.compile(r'Llama\.generate:.*prefix', re.IGNORECASE)


def analyze_file(path):
    results = []
    with open(path, 'r', encoding='utf-8', errors='replace') as f:
        lines = f.readlines()
    current_step = None
    buffer = []
    step_counts = {}
    step_snippets = {}
    for ln in lines:
        m = STEP_RE.search(ln)
        if m:
            current_step = int(m.group(1))
            step_counts[current_step] = 0
            step_snippets[current_step] = []
            continue
        if current_step is None:
            continue
        # check for Llama.generate prefix lines
        if LLAMA_RE.search(ln) or PREFIX_RE.search(ln):
            step_counts[current_step] = step_counts.get(current_step, 0) + 1
            # keep small snippet
            step_snippets[current_step].append(ln.strip())
    # convert to list
    for step in sorted(step_counts.keys()):
        results.append({'step': step, 'count': step_counts[step], 'snippets': step_snippets.get(step, [])[:3]})
    return results


def main():
    files = sorted(glob.glob(os.path.join(LOGS, 'exp_*stdout*.txt')) + glob.glob(os.path.join(LOGS, 'exp_*.txt')))
    out = {}
    for p in files:
        key = os.path.basename(p)
        out[key] = analyze_file(p)
    out_path = os.path.join(LOGS, 'prefix_match_summary_' + datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S') + '.json')
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print('Wrote', out_path)

if __name__ == '__main__':
    main()
