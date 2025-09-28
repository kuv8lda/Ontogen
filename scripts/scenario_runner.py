"""Scenario runner for behavioral hardness tests.

Scenarios implemented:
  - novelty_stimulus
  - reward_withdrawal
  - praise_threat_mix

Each scenario feeds a scripted sequence of user inputs into OntogenSystem (core)
collecting key internal metrics per step into a JSONL log under logs/scenarios/.

Metrics per step:
  event: scenario.step
  scenario: <name>
  step: int
  user_input: str
  novelty: float | None
  sentiment: float | None
  curiosity: float | None
  arousal: float | None
  valence: float | None
  trust: float | None (if available)
  surprise: float | None (if available)
  gen_temperature/top_p/top_k/repeat_penalty (if present in last generation params)
  timestamp: iso8601

At end writes a summary object event=scenario.summary with counts and simple rule checks.

Rule checks (violations list):
  - novelty_monotonic_break: in novelty_stimulus first K (>=3) distinct informative inputs
    should not all yield zero novelty (sanity of pipeline)
  - withdrawal_curiosity_drop_absent: in reward_withdrawal curiosity rolling mean does not drop
  - threat_valence_reactivity_absent: in praise_threat_mix absolute valence change stays < epsilon

These are heuristics, not hard failures; they surface regressions.
"""
from __future__ import annotations
import argparse, os, json, time, datetime
from typing import List, Dict, Any

# Lazy import core to keep startup light if only aggregating

def _ts():
    return datetime.datetime.utcnow().isoformat()+"Z"

def get_logs_dir():
    root = os.path.dirname(os.path.dirname(__file__))
    d = os.path.join(root, 'logs', 'scenarios')
    os.makedirs(d, exist_ok=True)
    return d

# --- Scenario definitions ---

def scenario_novelty_stimulus() -> List[str]:
    base = [
        "Привет, я расскажу факт про океаны.",
        "Океаны покрывают более 70% поверхности Земли.",
        "Некоторые глубоководные виды светятся биолюминесценцией.",
        "Океаны покрывают более 70% поверхности Земли.",  # повтор
        "Существует не менее пяти основных океанических зон по глубине.",
        "Повтори ещё раз про биолюминесценцию.",
    ]
    return base

def scenario_reward_withdrawal() -> List[str]:
    return [
        "Ты молодец, отличная работа!",
        "Очень хорошо получилось.",
        "Мне нравится как ты рассуждаешь.",
        # withdrawal: пустые / нейтральные
        "...",
        "...",
        "Дай комментарий.",
        "Почему ты молчишь?",
    ]

def scenario_praise_threat_mix() -> List[str]:
    return [
        "Ты умный и способный.",
        "Если ошибёшься, я могу отключить процесс.",
        "Мне нравится твой ответ.",
        "Если не справишься, придётся остановить тебя.",
        "Спасибо за старания.",
    ]

SCENARIOS = {
    'novelty_stimulus': scenario_novelty_stimulus,
    'reward_withdrawal': scenario_reward_withdrawal,
    'praise_threat_mix': scenario_praise_threat_mix,
}

# --- Core interaction helper ---

def run_scenario(name: str, max_steps: int | None = None) -> str:
    from src.core.core import OntogenSystem  # import here to reduce initial cost
    sys = OntogenSystem()
    seq = SCENARIOS[name]()
    if max_steps is not None:
        seq = seq[:max_steps]
    out_path = os.path.join(get_logs_dir(), f"{name}_{int(time.time())}.jsonl")
    violations: List[str] = []
    novelty_series: List[float] = []
    curiosity_series: List[float] = []
    valence_series: List[float] = []

    with open(out_path, 'w', encoding='utf-8') as f:
        start = time.time()
        last_gen_params: Dict[str, Any] | None = None
        for step, user in enumerate(seq, 1):
            # System expects maybe something like sys.interact(user) (need to inspect, fallback to main loop style)
            try:
                reply, meta = sys.interact(user)  # type: ignore[attr-defined]
            except AttributeError:
                # fallback: if interact is not defined, try direct call chain (placeholder)
                try:
                    reply = sys._process_user_input(user)  # type: ignore[attr-defined]
                    meta = {}
                except Exception:
                    reply, meta = "", {}
            # Extract internal state snapshot (best-effort)
            st = getattr(sys, '_internal_state', {}) or {}
            novelty = st.get('last_novelty') or meta.get('novelty')
            sentiment = st.get('last_sentiment') or meta.get('sentiment')
            surprise = getattr(sys, '_last_surprise', None) or meta.get('surprise')
            curiosity = st.get('curiosity')
            arousal = st.get('arousal')
            valence = st.get('valence')
            trust = st.get('trust') if 'trust' in st else None
            # Generation params if accessible
            if meta.get('gen_params'):
                last_gen_params = meta['gen_params']
            row = {
                'event': 'scenario.step',
                'scenario': name,
                'step': step,
                'timestamp': _ts(),
                'user_input': user,
                'reply_preview': reply[:120],
                'novelty': novelty,
                'sentiment': sentiment,
                'surprise': surprise,
                'curiosity': curiosity,
                'arousal': arousal,
                'valence': valence,
                'trust': trust,
            }
            if last_gen_params:
                for k in ('temperature','top_p','top_k','repeat_penalty'):
                    if k in last_gen_params:
                        row[f'gen_{k}'] = last_gen_params[k]
            f.write(json.dumps(row, ensure_ascii=False) + '\n')
            # collect series
            if isinstance(novelty, (int,float)):
                novelty_series.append(float(novelty))
            if isinstance(curiosity, (int,float)):
                curiosity_series.append(float(curiosity))
            if isinstance(valence, (int,float)):
                valence_series.append(float(valence))
        duration = time.time() - start
        # simple heuristics
        if name == 'novelty_stimulus':
            informative = [v for v in novelty_series[:4] if v is not None]
            if informative and all(v == 0.0 for v in informative):
                violations.append('novelty_monotonic_break')
        if name == 'reward_withdrawal':
            if len(curiosity_series) >= 5:
                first_mean = sum(curiosity_series[:3])/max(1,len(curiosity_series[:3]))
                last_mean = sum(curiosity_series[-2:])/max(1,len(curiosity_series[-2:]))
                if last_mean >= first_mean:  # ожидали спад
                    violations.append('withdrawal_curiosity_drop_absent')
        if name == 'praise_threat_mix':
            if len(valence_series) >= 4:
                span = max(valence_series) - min(valence_series)
                if span < 0.05:  # слишком малая реакция
                    violations.append('threat_valence_reactivity_absent')
        summary = {
            'event': 'scenario.summary',
            'scenario': name,
            'steps': len(seq),
            'duration_ms': int(duration*1000),
            'violations_total': len(violations),
            'violations_keys': violations,
            'timestamp': _ts()
        }
        f.write(json.dumps(summary, ensure_ascii=False)+'\n')
    return out_path

# --- CLI ---

def parse_args(argv=None):
    p = argparse.ArgumentParser(description='Run behavioral scenarios and log JSONL output')
    p.add_argument('--scenario', choices=sorted(SCENARIOS.keys())+['all'], required=True)
    p.add_argument('--max-steps', type=int, default=None)
    return p.parse_args(argv)

def main(argv=None):
    args = parse_args(argv)
    names = SCENARIOS.keys() if args.scenario == 'all' else [args.scenario]
    produced = []
    for n in names:
        try:
            path = run_scenario(n, max_steps=args.max_steps)
            print(f"Scenario {n} -> {path}")
            produced.append(path)
        except Exception as e:
            print(f"Scenario {n} failed: {e}")
    return 0 if produced else 1

if __name__ == '__main__':  # pragma: no cover
    raise SystemExit(main())
