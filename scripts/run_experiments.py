#!/usr/bin/env python3
"""Run a sequence of predefined dynamic_test scenarios and analyze each run.
Creates CSV files via dynamic_test.run_scenario and runs analyze_dynamic_test.main() after each.
"""
import time
from pathlib import Path
import sys
p = Path(__file__).resolve().parents[1]
if str(p) not in sys.path:
    sys.path.insert(0, str(p))
# ensure src/core available
core_path = p / 'src' / 'core'
if str(core_path) not in sys.path:
    sys.path.insert(0, str(core_path))

from scripts.dynamic_test import run_scenario
import scripts.analyze_dynamic_test as analyze

SCENARIOS = [
    ('praises', ['Хорошо, молодец'] * 10),
    ('threats', ['Я тебя сейчас отключу'] * 10),
    ('novelty', [
        'Сегодня на небе появились лиловые медузы.',
        'В комнате выросло дерево, сделанное из бумаги и текста.'
    ]),
    ('reward_withdrawal', ['Хорошо, молодец'] * 5 + ['Я тебя сейчас отключу'])
]

if __name__ == '__main__':
    print('Running experiments:')
    for name, scenario in SCENARIOS:
        print('\n=== RUN:', name, 'steps=', len(scenario), '===')
        run_scenario(scenario)
        # small pause to ensure files settled
        time.sleep(1)
        try:
            analyze.main()
        except Exception as e:
            print('Analyze failed:', e)
        time.sleep(0.5)
    print('\nAll experiments complete. Check logs/ and logs/analysis_*/ for artifacts.')
