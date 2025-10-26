"""Generic JSON scenario harness (P3 T-P3-030).

Usage (PowerShell):
  python -m scripts.dynamics_scenarios.run_scenario --file scripts/dynamics_scenarios/novelty_spike.json --log-suffix test

JSON schema:
  name: str
  steps: List[str]
  description: Optional[str]

Produces logs/scenarios/<name>_<ts>[_suffix].jsonl with scenario.step & scenario.summary events.
If core.OntogenSystem.interact отсутствует, использует fallback _process_user_input.
"""
from __future__ import annotations
import argparse, json, os, time, datetime
from typing import Any, Dict, List


def _ts_iso():
    return datetime.datetime.utcnow().isoformat()+"Z"


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="Run JSON-defined scenario")
    p.add_argument("--file", required=True, help="Path to scenario JSON file")
    p.add_argument("--max-steps", type=int, default=None, help="Optional max steps (truncate)")
    p.add_argument("--log-suffix", type=str, default=None, help="Optional suffix for log filename")
    return p.parse_args(argv)


def load_scenario(path: str) -> Dict[str, Any]:
    with open(path, 'r', encoding='utf-8') as f:
        obj = json.load(f)
    if 'name' not in obj or 'steps' not in obj:
        raise ValueError("Scenario JSON must contain 'name' and 'steps'")
    if not isinstance(obj['steps'], list):
        raise ValueError("'steps' must be a list of strings")
    return obj


def ensure_log_dir() -> str:
    d = os.path.join('logs', 'scenarios')
    os.makedirs(d, exist_ok=True)
    return d


def run(scn: Dict[str, Any], max_steps: int | None = None, suffix: str | None = None) -> str:
    from src.core.core import OntogenSystem  # local import to keep CLI light
    sys = OntogenSystem()
    steps: List[str] = scn['steps']
    if max_steps is not None:
        steps = steps[:max_steps]
    log_dir = ensure_log_dir()
    fname = f"{scn['name']}_{int(time.time())}" + (f"_{suffix}" if suffix else "") + ".jsonl"
    out_path = os.path.join(log_dir, fname)
    violations: List[str] = []
    nov_series: List[float] = []
    cur_series: List[float] = []
    val_series: List[float] = []
    with open(out_path, 'w', encoding='utf-8') as f:
        start = time.time()
        for idx, user in enumerate(steps, 1):
            try:
                if hasattr(sys, 'interact'):
                    reply, meta = sys.interact(user)  # type: ignore[attr-defined]
                else:
                    reply = getattr(sys, '_process_user_input', lambda x: "")(user)
                    meta = {}
            except Exception:
                reply, meta = "", {}
            st = getattr(sys, '_internal_state', {}) or {}
            novelty = st.get('last_novelty') or meta.get('novelty')
            curiosity = st.get('curiosity')
            valence = st.get('valence')
            sentiment = st.get('last_sentiment') or meta.get('sentiment')
            arousal = st.get('arousal')
            trust = st.get('trust')
            surprise = getattr(sys, '_last_surprise', None) or meta.get('surprise')
            if isinstance(novelty, (int,float)): nov_series.append(float(novelty))
            if isinstance(curiosity, (int,float)): cur_series.append(float(curiosity))
            if isinstance(valence, (int,float)): val_series.append(float(valence))
            row = {
                'event': 'scenario.step', 'scenario': scn['name'], 'index': idx,
                'timestamp': _ts_iso(), 'user_input': user, 'reply_preview': reply[:120],
                'novelty': novelty, 'curiosity': curiosity, 'valence': valence,
                'sentiment': sentiment, 'arousal': arousal, 'trust': trust, 'surprise': surprise,
                'state_after': {k: st.get(k) for k in ('trust','valence','curiosity','arousal','mood')}
            }
            f.write(json.dumps(row, ensure_ascii=False) + '\n')
        dur = time.time() - start
        if scn['name'] == 'reward_withdrawal' and len(cur_series) >= 5:
            if (sum(cur_series[-2:])/2.0) >= (sum(cur_series[:2])/2.0):
                violations.append('withdrawal_curiosity_drop_absent')
        if scn['name'] == 'praise_threat' and len(val_series) >= 4:
            span = max(val_series) - min(val_series)
            if span < 0.05:
                violations.append('threat_valence_reactivity_absent')
        if scn['name'] == 'novelty_spike' and nov_series[:3] and all(v == 0.0 for v in nov_series[:3]):
            violations.append('novelty_initial_flat')
        # Mixed stress saturation metrics (T-P3-038)
        saturation_metrics = {}
        if scn['name'] == 'mixed_stress':
            # Compute saturation ratio: fraction of values near extremes (>0.8 or <0.2)
            def sat_ratio(series):
                if not series:
                    return 0.0
                extreme_count = sum(1 for v in series if v > 0.8 or v < 0.2)
                return extreme_count / len(series)
            saturation_metrics = {
                'curiosity_saturation': sat_ratio(cur_series),
                'valence_saturation': sat_ratio(val_series),
                'novelty_range': max(nov_series) - min(nov_series) if nov_series else 0.0,
                'valence_swings': sum(1 for i in range(1, len(val_series)) if abs(val_series[i] - val_series[i-1]) > 0.3) if len(val_series) > 1 else 0
            }
            # Validation: high saturation expected
            if saturation_metrics.get('valence_saturation', 0) < 0.2:
                violations.append('mixed_stress_low_saturation')
            if saturation_metrics.get('valence_swings', 0) < 3:
                violations.append('mixed_stress_low_reactivity')
        summary = {
            'event': 'scenario.summary', 'scenario': scn['name'], 'steps': len(steps),
            'duration_ms': int(dur*1000), 'violations_total': len(violations),
            'violations_keys': violations, 'saturation_metrics': saturation_metrics if saturation_metrics else None,
            'timestamp': _ts_iso()
        }
        f.write(json.dumps(summary, ensure_ascii=False) + '\n')
    return out_path


def main(argv=None):
    args = parse_args(argv)
    scn = load_scenario(args.file)
    path = run(scn, max_steps=args.max_steps, suffix=args.log_suffix)
    print(f"Scenario log -> {path}")
    return 0


if __name__ == '__main__':  # pragma: no cover
    raise SystemExit(main())
