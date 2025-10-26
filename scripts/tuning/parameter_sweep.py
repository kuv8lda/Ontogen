"""
Run a small parameter sweep over dynamics tunables and record summary statistics.
Saves CSV to logs/tuning/sweep_results.csv and creates PNG/HTML comparatives.
Graceful fallback if plotly/pandas not available.
"""
import os, csv, json, argparse, time
from itertools import product
import math, random

# Ensure repo root and src/ are on sys.path so top-level imports like `brain`
# and `memory` resolve when this script is run directly.
import sys
ROOT = os.path.abspath(os.path.join(os.getcwd()))
SRC_DIR = os.path.join(ROOT, 'src')
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

ROOT = os.path.abspath(os.path.join(os.getcwd()))
LOG_DIR = os.path.join(ROOT, 'logs', 'tuning')
os.makedirs(LOG_DIR, exist_ok=True)

# CLI (moved earlier so we can control stubbing)
parser = argparse.ArgumentParser(description='Parameter sweep for Ontogen dynamics (extended P2 T-P2-024)')
parser.add_argument('--dense', action='store_true', help='Use denser parameter grid')
parser.add_argument('--seed', type=int, default=0, help='Random seed (0 for deterministic default)')
parser.add_argument('--outdir', type=str, default=LOG_DIR, help='Output directory for logs/tuning')
parser.add_argument('--no-stub', action='store_true', help='Do not inject lightweight stubs (use real backends)')
parser.add_argument('--include-thresholds', action='store_true', help='Include SEMANTIC_NOVELTY_ALPHA & decay params in grid')
parser.add_argument('--mapping-v2', action='store_true', help='Force ONT_GEN_MAPPING_V2=1 for sweep runs')
args = parser.parse_args()

# Prevent heavy model initialization during import by ensuring lightweight stubs are available.
# If the real `brain`, `saiga_backend`, or `memory` modules attempt heavy loads on import,
# create minimal stand-ins in sys.modules before importing OntogenSystem.
import sys
import types

_STUB_MODULE_NAMES = ['brain', 'saiga_backend', 'memory', 'environment', 'behavior']
# Inject stubs only if not explicitly disabled by --no-stub
if not getattr(args, 'no_stub', False):
    for _m in _STUB_MODULE_NAMES:
        if _m not in sys.modules:
            sys.modules[_m] = types.ModuleType(_m)
            # minimal classes expected by core: Brain, SaigaBrain, Memory, World, BehaviorManager
            if _m == 'brain':
                class Brain:
                    def __init__(self, *args, **kwargs):
                        pass
                sys.modules[_m].Brain = Brain
            if _m == 'saiga_backend':
                class SaigaBrain:
                    def __init__(self, *args, **kwargs):
                        pass
                sys.modules[_m].SaigaBrain = SaigaBrain
            if _m == 'memory':
                class Memory:
                    def __init__(self, *args, **kwargs):
                        pass
                sys.modules[_m].Memory = Memory
            if _m == 'environment':
                class World:
                    def __init__(self, *args, **kwargs):
                        pass
                sys.modules[_m].World = World
            if _m == 'behavior':
                class BehaviorManager:
                    def __init__(self, *args, **kwargs):
                        pass
                sys.modules[_m].BehaviorManager = BehaviorManager

from src.core.core import OntogenSystem
from src.core.logging_bootstrap import get_logger

_log = get_logger()

# Use a lightweight DummyBrain to avoid loading heavy models during sweep
class DummyBrain:
    def __init__(self):
        self.last_surprise = 0.0
        self.last_surprise_source = 'none'
    def embed(self, txt):
        return None

class DummyMemory:
    def compute_tfidf_novelty(self, txt, n_results=3):
        # simple deterministic novelty based on text length
        return min(1.0, len(txt) / 100.0)
    def semantic_available(self):
        return False
    def retrieve_memories(self, **kwargs):
        return []

# Grid of params to sweep (small grid to keep runtime reasonable)
def build_grids(dense=False):
    if dense:
        surprise_divisors = [5.0, 10.0, 20.0, 40.0]
        surprise_gains = [0.05, 0.08, 0.12, 0.18, 0.25]
        novelty_gains = [0.03, 0.06, 0.12]
        valence_gains = [0.01, 0.03, 0.06]
    else:
        surprise_divisors = [10.0, 20.0, 40.0]
        surprise_gains = [0.08, 0.15, 0.25]
        novelty_gains = [0.05, 0.12]
        valence_gains = [0.02, 0.05]
    return surprise_divisors, surprise_gains, novelty_gains, valence_gains

rows = []
run_dir = os.path.join(LOG_DIR, 'runs')
os.makedirs(run_dir, exist_ok=True)
meta = {
    'timestamp': time.time(),
    'script': 'scripts/tuning/parameter_sweep.py',
    'no_stub': bool(getattr(args, 'no_stub', False)),
}

if args.seed:
    random.seed(args.seed)
    meta['seed'] = args.seed
else:
    meta['seed'] = None
surprise_divisors, surprise_gains, novelty_gains, valence_gains = build_grids(dense=args.dense)

# record start time
_start = time.time()
# Extended parameter sets (T-P2-024): semantic_alpha, emotion_decay_fast, mood_decay_slow, trust_sat_cap, valence_sat_cap
extra_param_sets = [(None, None, None, None, None)]
if args.include_thresholds:
    extra_param_sets = [
        (0.3, 0.05, 0.005, 0.90, 0.90),
        (0.5, 0.08, 0.008, 0.95, 0.95),
        (0.7, 0.1, 0.01, 0.98, 0.98),
    ]

if args.mapping_v2:
    os.environ['ONT_GEN_MAPPING_V2'] = '1'

for div, sg, ng, vg, (sem_alpha, emo_decay, mood_decay, trust_cap, val_cap) in product(surprise_divisors, surprise_gains, novelty_gains, valence_gains, extra_param_sets):
    params = {
        'surprise_divisor': div,
        'surprise_arousal_gain': sg,
        'novelty_curiosity_gain': ng,
        'valence_curiosity_gain': vg,
        'trust_surprise_penalty': 0.03,
        'valence_negative_sent_penalty': 0.04,
    }
    if sem_alpha is not None:
        params['semantic_novelty_alpha'] = sem_alpha
    if emo_decay is not None:
        os.environ['EMOTION_DECAY_FAST'] = str(emo_decay)
    if mood_decay is not None:
        os.environ['MOOD_DECAY_SLOW'] = str(mood_decay)
    if trust_cap is not None:
        os.environ['TRUST_SAT_CAP'] = str(trust_cap)
    if val_cap is not None:
        os.environ['VALENCE_SAT_CAP'] = str(val_cap)
    sys = OntogenSystem()
    # Override with dummy brain/memory to ensure lightweight behavior
    sys.brain = DummyBrain()
    sys.memory = DummyMemory()
    sys.dynamics_params.update(params)

    # Run a short synthetic sequence: baseline -> surprising event -> calm -> negative sentiment
    seq = [
        ("Обычная сцена", 0.0, ""),
        ("Внезапный шум и вспышка света", 15.0, ""),
        ("Тихая комната", 0.0, ""),
        ("Ошибка: не получилось", 0.0, "не получилось")
    ]
    # Starting copy of internal state
    before = dict(sys.internal_state)
    for obs, surprise_val, resp in seq:
        sys.brain.last_surprise = surprise_val
        sys._last_surprise = surprise_val
        # capture per-step internal_state for this run
        sys._update_internal_state(obs, resp, {})
        # append snapshot to per-run timeseries list
        if not hasattr(sys, '_ts_samples'):
            sys._ts_samples = []
        sys._ts_samples.append(dict(sys.internal_state))
    after = dict(sys.internal_state)

    # Save per-run time-series to JSON for later analysis
    run_name = f"run_div{div}_sg{sg}_ng{ng}_vg{vg}".replace('.', '_')
    run_path = os.path.join(run_dir, f"{run_name}.json")
    try:
        with open(run_path, 'w', encoding='utf-8') as rf:
            json.dump(getattr(sys, '_ts_samples', []), rf, ensure_ascii=False, indent=2)
    except Exception:
        pass
    # Also save per-run CSV (tabular) for easier analysis
    try:
        csv_fields = ['step', 'trust', 'arousal', 'valence', 'curiosity', 'mood', 'focus']
        run_csv = os.path.join(run_dir, f"{run_name}.csv")
        with open(run_csv, 'w', newline='', encoding='utf-8') as cf:
            writer = csv.DictWriter(cf, fieldnames=csv_fields)
            writer.writeheader()
            for i, sample in enumerate(getattr(sys, '_ts_samples', [])):
                row_out = {
                    'step': i,
                    'trust': sample.get('trust'),
                    'arousal': sample.get('arousal'),
                    'valence': sample.get('valence'),
                    'curiosity': sample.get('curiosity'),
                    'mood': sample.get('mood'),
                    'focus': sample.get('focus'),
                }
                writer.writerow(row_out)
    except Exception:
        pass

    row = {
        'surprise_divisor': div,
        'surprise_gain': sg,
        'novelty_gain': ng,
        'valence_gain': vg,
        'semantic_alpha': sem_alpha,
        'emotion_decay_fast': emo_decay,
        'mood_decay_slow': mood_decay,
        'trust_sat_cap': trust_cap,
        'valence_sat_cap': val_cap,
        'arousal_before': before.get('arousal', ''),
        'arousal_after': after.get('arousal', ''),
        'curiosity_before': before.get('curiosity', ''),
        'curiosity_after': after.get('curiosity', ''),
        'trust_before': before.get('trust', ''),
        'trust_after': after.get('trust', ''),
        'valence_before': before.get('valence', ''),
        'valence_after': after.get('valence', ''),
    }
    rows.append(row)

# write CSV
csv_path = os.path.join(LOG_DIR, 'sweep_results.csv')
with open(csv_path, 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    for r in rows:
        writer.writerow(r)

# Try to produce plots (plotly if available, matplotlib fallback)
try:
    import pandas as pd
    import plotly.express as px
    df = pd.DataFrame(rows)
    fig = px.scatter(df, x='surprise_divisor', y='arousal_after', color='surprise_gain', symbol='novelty_gain', title='Sweep: arousal_after')
    html_path = os.path.join(LOG_DIR, 'sweep_arousal.html')
    fig.write_html(html_path, include_plotlyjs='cdn')
    _log.info('tuning.sweep.plot.html_saved', path=html_path, points=len(rows))
except Exception:
    try:
        import matplotlib.pyplot as plt
        import numpy as np
        # Simple PNG: mean arousal_after per surprise_divisor
        import collections
        agg = collections.defaultdict(list)
        for r in rows:
            agg[r['surprise_divisor']].append(float(r['arousal_after']))
        xs = sorted(agg.keys())
        ys = [sum(agg[x]) / len(agg[x]) for x in xs]
        plt.figure()
        plt.plot(xs, ys, marker='o')
        plt.xlabel('surprise_divisor')
        plt.ylabel('mean arousal_after')
        plt.title('Sweep mean arousal_after')
        png_path = os.path.join(LOG_DIR, 'sweep_arousal.png')
        plt.savefig(png_path)
        _log.info('tuning.sweep.plot.png_saved', path=png_path, points=len(rows))
    except Exception:
        _log.warning('tuning.sweep.plot.none_available', csv=csv_path)

_log.info('tuning.sweep.finished', csv=csv_path, rows=len(rows))

# Save metadata about this sweep run
try:
    meta['grid_sizes'] = {
        'surprise_divisors': len(surprise_divisors),
        'surprise_gains': len(surprise_gains),
        'novelty_gains': len(novelty_gains),
        'valence_gains': len(valence_gains),
    }
    meta['runtime_seconds'] = None
    meta_path = os.path.join(LOG_DIR, f"metadata_{int(meta['timestamp'])}.json")
    with open(meta_path, 'w', encoding='utf-8') as mf:
        json.dump(meta, mf, ensure_ascii=False, indent=2)
    _log.info('tuning.sweep.metadata.saved', path=meta_path)
except Exception:
    pass
