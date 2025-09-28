"""
Автоматический запуск серии экспериментов (A/B/C) с разными переменными окружения,
логированием stdout+stderr, парсингом prefix-match и агрегацией результатов.

- A: память отключена (ONT_MEMORY_STORE=0)
- B: память включена, dedupe (ONT_MEMORY_STORE=1, MEMORY_STORE_MIN_NOVELTY=0.1)
- C: память + nonce + gen param tuning + memory truncation (ONT_MEMORY_STORE=1, MEMORY_STORE_MIN_NOVELTY=0.1, USE_NONCE=1, GENPARAM_TUNE=1)

Для каждого эксперимента:
- Запускает dynamic_test.py через run_capture_and_merge.py
- Сохраняет лог и merged CSV в отдельную папку logs/exp_<variant>_<ts>/
- Собирает summary.json с основными метриками (steps, avg_resp_len, avg_prefix_match_count, avg_novelty, avg_sentiment)
- В конце пишет общий summary по всем вариантам

Запуск:
  python scripts/run_experiment_batch.py
"""
import sys
import os
import subprocess
import datetime
import json
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOGS_DIR = ROOT / "logs"
SCRIPT_RUNNER = ROOT / "scripts" / "run_capture_and_merge.py"
DYNAMIC_TEST = ROOT / "scripts" / "dynamic_test.py"

EXPERIMENTS = [
    {
        "name": "A",
        "env": {"ONT_MEMORY_STORE": "0"},
        "desc": "Память отключена"
    },
    {
        "name": "B",
        "env": {"ONT_MEMORY_STORE": "1", "MEMORY_STORE_MIN_NOVELTY": "0.1"},
        "desc": "Память + dedupe"
    },
    {
        "name": "C",
        "env": {"ONT_MEMORY_STORE": "1", "MEMORY_STORE_MIN_NOVELTY": "0.1", "USE_NONCE": "1", "GENPARAM_TUNE": "1"},
        "desc": "Память + nonce + tuning + truncation"
    }
]

def find_latest_merged_csv() -> Path:
    files = list(LOGS_DIR.glob("*with_prefix.csv"))
    if not files:
        return None
    files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0]


def run_experiment(variant: dict, ts: str, dry_run: bool = False) -> dict:
    exp_name = variant["name"]
    env = os.environ.copy()
    env.update(variant["env"])
    out_dir = LOGS_DIR / f"exp_{exp_name}_{ts}"
    out_dir.mkdir(exist_ok=True)
    log_path = out_dir / f"stdout.log"
    csv_path = out_dir / f"dynamic_test.csv"
    merged_csv_path = out_dir / f"dynamic_test_with_prefix.csv"

    # Запуск через run_capture_and_merge.py
    # Do not pass --csv: dynamic_test creates its own timestamped CSV in logs/
    cmd = [sys.executable, str(SCRIPT_RUNNER), "--script", str(DYNAMIC_TEST), "--log", str(log_path)]
    print(f"Запуск варианта {exp_name}: {variant['desc']}")
    if dry_run:
        print("[dry-run] команда:", " ".join(cmd))
        # simulate by finding latest merged csv
        merged_csv_path = find_latest_merged_csv()
        if not merged_csv_path:
            return {"name": exp_name, "error": "no merged csv (dry-run)"}
        print(f"[dry-run] использую {merged_csv_path}")
        ret = subprocess.CompletedProcess(args=cmd, returncode=0)
    else:
        ret = subprocess.run(cmd, env=env, cwd=ROOT)
        print(f"Вариант {exp_name} завершён, код: {ret.returncode}")

    # After runner finishes, find the latest merged CSV produced in LOGS_DIR
    candidates = list(LOGS_DIR.glob("*with_prefix.csv"))
    candidates.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    if not candidates:
        print(f"Merged CSV не найден для {exp_name}")
        return {"name": exp_name, "error": "no merged csv"}
    merged_csv_path = candidates[0]
    # copy to experiment folder for isolation
    try:
        import shutil
        shutil.copy2(str(merged_csv_path), str(out_dir / merged_csv_path.name))
        merged_csv_path = out_dir / merged_csv_path.name
    except Exception:
        # if copy fails, keep the original path
        merged_csv_path = candidates[0]

    # Соберём summary
    summary = analyze_csv(merged_csv_path)
    summary["name"] = exp_name
    summary["desc"] = variant["desc"]
    summary["log_path"] = str(log_path)
    summary["csv_path"] = str(merged_csv_path)
    with (out_dir / "summary.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    return summary


def analyze_csv(csv_path: Path) -> dict:
    import csv
    rows = []
    with csv_path.open("r", encoding="utf-8", errors="replace") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    steps = len(rows)
    resp_lens = [len(row.get("response", "")) for row in rows]
    prefix_counts = [int(row.get("prefix_match_count", "0")) for row in rows]
    novelty = [float(row.get("novelty", "0")) for row in rows]
    sentiment = [float(row.get("sentiment", "0")) for row in rows]
    return {
        "steps": steps,
        "avg_resp_len": sum(resp_lens) / steps if steps else 0,
        "avg_prefix_match_count": sum(prefix_counts) / steps if steps else 0,
        "avg_novelty": sum(novelty) / steps if steps else 0,
        "avg_sentiment": sum(sentiment) / steps if steps else 0,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action='store_true', help="Не запускать модель, использовать последний merged CSV для симуляции")
    parser.add_argument("--parse-only", action='store_true', help="Не запускать эксперименты, разбирает последний merged CSV и создаёт summary")
    args = parser.parse_args()

    ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    all_summaries = []

    if args.parse_only:
        merged = find_latest_merged_csv()
        if not merged:
            print("Не найден merged CSV для парсинга")
            return
        print(f"Parse-only: анализ {merged}")
        summary = analyze_csv(merged)
        summary['csv_path'] = str(merged)
        all_summaries.append(summary)
    else:
        for variant in EXPERIMENTS:
            summary = run_experiment(variant, ts, dry_run=args.dry_run)
            all_summaries.append(summary)

    # Сохраним общий summary
    out_summary = LOGS_DIR / f"batch_summary_{ts}.json"
    with out_summary.open("w", encoding="utf-8") as f:
        json.dump(all_summaries, f, ensure_ascii=False, indent=2)
    print(f"Сводка по всем экспериментам сохранена: {out_summary}")

if __name__ == "__main__":
    main()
