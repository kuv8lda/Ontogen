"""Экспорт подробных событий prefix-match из логов stdout в JSON.

Usage:
  python scripts/export_prefix_events.py /path/to/stdout.log

Выводит файл <stdout.log>.prefix_events.json рядом с исходным логом и печатает путь.
"""
from pathlib import Path
import re
import json
import sys

PREFIX_RE = re.compile(r"Llama\.generate:\s*(\d+) prefix-match hit, remaining (\d+) prompt tokens to eval")
STEP_RE = re.compile(r"^--- STEP (\d+) ---$")


def parse_log(log_path: Path):
    events = []
    lines = log_path.read_text(encoding='utf-8', errors='replace').splitlines()
    # Build mapping of line index -> step if present
    step_at = {}
    for i, line in enumerate(lines):
        m = STEP_RE.match(line.strip())
        if m:
            step_at[i] = int(m.group(1))

    # For each prefix line, find nearest previous step (search back up to 500 lines)
    for i, line in enumerate(lines):
        m = PREFIX_RE.search(line)
        if m:
            hit = int(m.group(1))
            remaining = int(m.group(2))
            # search back
            step = None
            for j in range(i, max(-1, i-500), -1):
                if j in step_at:
                    step = step_at[j]
                    break
            # also try forward small window if not found
            if step is None:
                for j in range(i+1, min(len(lines), i+50)):
                    if j in step_at:
                        step = step_at[j]
                        break
            events.append({
                'line_index': i,
                'raw': line,
                'hit': hit,
                'remaining': remaining,
                'step': step,
            })
    return events


def main():
    if len(sys.argv) < 2:
        print("Usage: python scripts/export_prefix_events.py /path/to/stdout.log")
        raise SystemExit(2)
    p = Path(sys.argv[1])
    if not p.exists():
        print(f"Log not found: {p}")
        raise SystemExit(2)
    events = parse_log(p)
    out = p.with_suffix(p.suffix + '.prefix_events.json')
    out.write_text(json.dumps(events, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f"Saved {out}")


if __name__ == '__main__':
    main()
