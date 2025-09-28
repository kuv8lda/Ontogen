"""
Запускает указанный Python-скрипт как отдельный процесс, перенаправляет stdout+stderr в лог-файл
(стримя в консоль и сохраняя в файл), затем парсит лог на предмет сообщений типа
"Llama.generate: <N> prefix-match" и встраивает найденные счётчики в CSV, созданный `dynamic_test.py`.

Использование:
  python scripts/run_capture_and_merge.py --script scripts/dynamic_test.py
  python scripts/run_capture_and_merge.py --script scripts/dynamic_test.py --log logs/run_custom.log
  python scripts/run_capture_and_merge.py --script scripts/dynamic_test.py --csv logs/dynamic_test_20250901_205347.csv

Поведение по умолчанию:
 - Запускает `scripts/dynamic_test.py` в том же окружении Python (sys.executable).
 - Сохраняет лог в `logs/run_<timestamp>.log`.
 - Ищет самый свежий CSV `logs/dynamic_test_*.csv`, если аргумент --csv не указан.
 - Создаёт файл с объединёнными данными: `<orig_csv>_with_prefix.csv`.

Работает кросс-платформенно (Windows/macOS/Linux) — ключевой момент: скрипт запускает
целевой сценарий как внешний процесс и читает его stdout/stderr через канал (pipe),
что надёжно захватывает также сообщения нативных библиотек, печатаемых в процессе.
"""

from __future__ import annotations
import sys
import os
import argparse
import subprocess
import datetime
import re
import csv
from pathlib import Path
from typing import Dict, Tuple, Optional

ROOT = Path(__file__).resolve().parents[1]
LOGS_DIR = ROOT / "logs"
LOGS_DIR.mkdir(exist_ok=True)

STEP_RE = re.compile(r"---\s*STEP\s*(\d+)\s*---")
# examples seen: "Llama.generate: 159 prefix-match hit, remaining 42 prompt tokens to eval"
PREFIX_RE = re.compile(r"Llama\.generate:\s*(\d+)\s*prefix[- ]match", re.IGNORECASE)
ALT_PREFIX_RE = re.compile(r"(prefix[- ]match).*?(\d+)", re.IGNORECASE)


def parse_prefix_counts_from_log(log_path: Path) -> Dict[int, int]:
    """Вернёт словарь step -> суммарное количество prefix-match в этом шаге.

    Улучшенная логика:
    - Читаем все строки в список (безопасно для наших логов).
    - Итерируем по строкам по индексу. При нахождении маркера шага обновляем
      `current_step_index` и `current_step`.
    - При обнаружении строки с PREFIX_RE пытаемся привязать её к `current_step`.
      Если текущий шаг неизвестен, ищем ближайший предыдущий маркер `--- STEP N ---`
      в пределах `backref_window` строк (по умолчанию 200). Если и он не найден,
      присваиваем ключ -1.
    """
    counts: Dict[int, int] = {}
    try:
        with log_path.open("r", encoding="utf-8", errors="replace") as f:
            lines = [ln.rstrip("\n") for ln in f]
    except FileNotFoundError:
        print(f"Лог-файл не найден: {log_path}")
        return counts

    current_step: Optional[int] = None
    current_step_index: Optional[int] = None
    backref_window = 200

    for idx, raw in enumerate(lines):
        line = raw.strip()
        if not line:
            continue
        m = STEP_RE.search(line)
        if m:
            try:
                current_step = int(m.group(1))
                current_step_index = idx
            except Exception:
                current_step = None
                current_step_index = None
            continue

        m2 = PREFIX_RE.search(line)
        if m2:
            try:
                val = int(m2.group(1))
            except Exception:
                val = 1

            # Найдём ближайший маркер шага: сначала назад, затем форвард в пределах окна
            key = None
            # поиск назад
            start = max(0, idx - backref_window)
            for j in range(idx - 1, start - 1, -1):
                mstep = STEP_RE.search(lines[j])
                if mstep:
                    try:
                        key = int(mstep.group(1))
                        break
                    except Exception:
                        continue
            # если не найден назад — попробуем вперёд
            if key is None:
                end = min(len(lines) - 1, idx + backref_window)
                for j in range(idx + 1, end + 1):
                    mstep = STEP_RE.search(lines[j])
                    if mstep:
                        try:
                            key = int(mstep.group(1))
                            break
                        except Exception:
                            continue

            if key is None:
                key = -1

            counts[key] = counts.get(key, 0) + val
            continue

        # fallback: try alt pattern
        m3 = ALT_PREFIX_RE.search(line)
        if m3:
            nums = re.findall(r"(\d+)", line)
            if nums:
                val = int(nums[0])
            else:
                val = 1

            key = current_step
            if key is None:
                start = max(0, idx - backref_window)
                found = None
                for j in range(idx - 1, start - 1, -1):
                    mstep = STEP_RE.search(lines[j])
                    if mstep:
                        try:
                            found = int(mstep.group(1))
                            break
                        except Exception:
                            continue
                key = found if found is not None else -1

            counts[key] = counts.get(key, 0) + val

    return counts


def find_latest_dynamic_csv(logs_dir: Path) -> Optional[Path]:
    files = list(logs_dir.glob("dynamic_test_*.csv"))
    if not files:
        return None
    files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0]


def merge_prefix_counts_into_csv(orig_csv: Path, prefix_counts: Dict[int, int]) -> Path:
    # read csv, update/add 'prefix_match_count' column by matching 'step' column if present
    out_path = orig_csv.with_name(orig_csv.stem + "_with_prefix" + orig_csv.suffix)

    with orig_csv.open("r", encoding="utf-8", errors="replace", newline='') as inf:
        reader = list(csv.DictReader(inf))
        fieldnames = reader[0].keys() if reader else []
        fieldnames = list(fieldnames)
        if 'prefix_match_count' not in fieldnames:
            fieldnames = fieldnames + ['prefix_match_count']

    # Update rows
    updated_rows = []
    for i, row in enumerate(reader):
        step_key = None
        if 'step' in row and row['step'].strip() != '':
            try:
                step_key = int(row['step'])
            except Exception:
                step_key = None
        # prefer explicit match by step
        if step_key is not None and step_key in prefix_counts:
            row['prefix_match_count'] = str(prefix_counts.get(step_key, 0))
        else:
            # fallback: if there is per-row mapping to -1 (undetected step), assign -1 counts to first row(s)
            if -1 in prefix_counts:
                # Only put the total in the first row if we can't match steps
                if i == 0:
                    row['prefix_match_count'] = str(prefix_counts.get(-1, 0))
                else:
                    row['prefix_match_count'] = row.get('prefix_match_count', '')
            else:
                row['prefix_match_count'] = row.get('prefix_match_count', '')
        updated_rows.append(row)

    with out_path.open("w", encoding="utf-8", errors="replace", newline='') as outf:
        writer = csv.DictWriter(outf, fieldnames=fieldnames)
        writer.writeheader()
        for r in updated_rows:
            writer.writerow(r)

    return out_path


def run_subprocess_and_log(command: list, log_path: Path, cwd: Path) -> int:
    # Запускаем внешний процесс, стримим вывод в файл и на stdout
    with log_path.open("w", encoding="utf-8", errors="replace") as logfile:
        # Используем universal newlines (text mode) для кросс-платформенности
        proc = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=cwd, text=True, bufsize=1, encoding='utf-8', errors='replace')
        assert proc.stdout is not None
        try:
            for line in proc.stdout:
                logfile.write(line)
                logfile.flush()
                # также печатаем в stdout вызывающего процесса
                sys.stdout.write(line)
                sys.stdout.flush()
        except Exception as e:
            print("Ошибка при чтении stdout процесса:", e)
        ret = proc.wait()
        return ret


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--script", default="scripts/dynamic_test.py", help="Целевой скрипт для запуска (относительно корня проекта)")
    parser.add_argument("--log", default=None, help="Путь для сохранения объединённого stdout+stderr")
    parser.add_argument("--csv", default=None, help="Явный путь к CSV, созданному динамическим тестом (опционально)")
    parser.add_argument("--no-merge", dest='merge', action='store_false', help="Не выполнять merge после завершения")
    parser.add_argument("--parse-only", dest='parse_only', action='store_true', help="Только распарсить существующий лог (--log) и вмерджить в CSV (--csv)")
    args = parser.parse_args(argv)

    script_path = (ROOT / args.script).resolve()
    if not script_path.exists():
        print(f"Скрипт не найден: {script_path}")
        return 2

    ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    log_path = Path(args.log) if args.log else (LOGS_DIR / f"run_{ts}.log")

    if args.parse_only:
        if not log_path.exists():
            print(f"Лог-файл для парсинга не найден: {log_path}")
            return 3
        print(f"Разбор существующего файла лога: {log_path} (без запуска процесса)")
        ret = 0
    else:
        print(f"Запуск {script_path} как отдельного процесса; лог: {log_path}")
        cmd = [sys.executable, str(script_path)]
        ret = run_subprocess_and_log(cmd, log_path, cwd=ROOT)
        print(f"Процесс завершился с кодом {ret}")

    if not args.merge:
        print("Merge отключён (--no-merge) — выход.")
        return ret

    csv_path = Path(args.csv) if args.csv else find_latest_dynamic_csv(LOGS_DIR)
    if csv_path is None or not csv_path.exists():
        print("CSV динамического теста не найден. Убедитесь, что скрипт создал файл logs/dynamic_test_*.csv или передайте --csv PATH")
        return ret

    print(f"Парсим лог {log_path} для поиска prefix-match и мерджим в {csv_path}")
    counts = parse_prefix_counts_from_log(log_path)
    print(f"Найденные счётчики (step -> count): {counts}")
    out_csv = merge_prefix_counts_into_csv(csv_path, counts)
    print(f"Сохранён объединённый CSV: {out_csv}")
    return ret


if __name__ == '__main__':
    raise SystemExit(main())
