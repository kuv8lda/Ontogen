"""Scenario Runner (Phase 1)

Implements minimal regression harness for Ontogen internal state dynamics.
Reference: docs/scenario_harness_design.md

Values: бережность (disable heavy generation), устойчивость (fail-soft),
прозрачность (structured events scenario.step / scenario.summary).
"""
from __future__ import annotations

from dataclasses import dataclass
import json, os, time, glob, random, traceback, datetime
from typing import Any, Dict, List

try:  # structured logger
    from src.core.logging_bootstrap import get_logger as _get_struct_logger  # type: ignore
    _struct_log = _get_struct_logger()
except Exception:  # pragma: no cover
    _struct_log = None  # type: ignore

try:
    from src.core.core import OntogenSystem  # type: ignore
except Exception as e:  # pragma: no cover
    raise RuntimeError(f"Cannot import OntogenSystem: {e}")

STATE_KEYS = ("trust", "valence", "curiosity", "arousal", "mood")


@dataclass
class ExpectationViolation:
    key: str
    rule: str
    before: Any
    after: Any
    delta: Any

    def as_str(self) -> str:
        return f"{self.key}:{self.rule} (b={self.before} a={self.after} d={self.delta})"


def _snapshot_state(system: OntogenSystem) -> Dict[str, float]:
    out: Dict[str, float] = {}
    for k in STATE_KEYS:
        try:
            v = system.internal_state.get(k)
            if isinstance(v, (int, float)):
                out[k] = float(v)
        except Exception:
            pass
    return out


def _validate_expectations(expect: Dict[str, Any], before: Dict[str, float], after: Dict[str, float]) -> List[ExpectationViolation]:
    violations: List[ExpectationViolation] = []
    for key, rules in (expect or {}).items():
        try:
            if key not in after:
                violations.append(ExpectationViolation(key, 'missing_after', before.get(key), None, None))
                continue
            b = before.get(key, 0.0)
            a = after.get(key, 0.0)
            d = a - b
            if 'range' in rules and isinstance(rules['range'], list) and len(rules['range']) == 2:
                low, high = rules['range']
                if a < low or a > high:
                    violations.append(ExpectationViolation(key, f"range[{low},{high}]", b, a, d))
            if 'min' in rules and a < rules['min']:
                violations.append(ExpectationViolation(key, f"min({rules['min']})", b, a, d))
            if 'max' in rules and a > rules['max']:
                violations.append(ExpectationViolation(key, f"max({rules['max']})", b, a, d))
            if 'min_delta' in rules and d < rules['min_delta']:
                violations.append(ExpectationViolation(key, f"min_delta({rules['min_delta']})", b, a, d))
            if 'max_delta' in rules and d > rules['max_delta']:
                violations.append(ExpectationViolation(key, f"max_delta({rules['max_delta']})", b, a, d))
        except Exception:
            violations.append(ExpectationViolation(key, 'exception', before.get(key), after.get(key), None))
    return violations


def _apply_seed(seed):
    if seed is None:
        return
    try:
        random.seed(seed)
    except Exception:
        pass
    try:
        import numpy as np  # type: ignore
        np.random.seed(seed)
    except Exception:
        pass


def run_scenario(path: str) -> Dict[str, Any]:
    """Run a single scenario JSON file and return summary.

    Path handling robustness: callers may pass relative paths from arbitrary
    working directories (e.g. direct python -c invocation). We normalize to
    an absolute path early and perform an existence check before attempting
    to open; this avoids confusing double-backslash errors on Windows and
    produces a consistent structured error event.
    """
    t0 = time.time()
    violations_total = 0
    violations_keys: set[str] = set()
    steps_executed = 0
    # Normalize path (absolute). Retain original base name for summary even if load fails.
    orig_path = path
    try:
        path = os.path.abspath(path)
    except Exception:
        # fallback: keep original
        pass
    base_name = os.path.splitext(os.path.basename(path))[0]
    if not os.path.exists(path):
        err_msg = f"file_not_found:{orig_path} -> {path}"
        if _struct_log:
            try:
                _struct_log.error('scenario.load.error', path=path, err=err_msg)
            except Exception:
                pass
        return {
            'name': base_name,
            'steps': 0,
            'violations_total': -1,
            'violations_keys': [],
            'duration_ms': int((time.time() - t0) * 1000),
            'error': err_msg,
        }
    try:
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        if _struct_log:
            try:
                _struct_log.error('scenario.load.error', path=path, err=str(e))
            except Exception:
                pass
        return {
            'name': base_name,
            'steps': 0,
            'violations_total': -1,
            'violations_keys': [],
            'duration_ms': int((time.time() - t0) * 1000),
            'error': str(e)
        }
    name = data.get('name', base_name)
    cfg = data.get('config', {}) or {}
    max_steps_cfg = int(cfg.get('max_steps', 0)) or None
    allow_generation = bool(cfg.get('allow_generation', False))
    seed = cfg.get('seed')
    _apply_seed(seed)
    # JSONL logging setup (Phase 1.1) behind env flag ONT_SCENARIO_JSONL=1 (default on if not set)
    enable_jsonl = os.getenv('ONT_SCENARIO_JSONL', '1') in ('1','true','True')
    jsonl_dir = os.getenv('ONT_SCENARIO_JSONL_DIR', 'logs/scenarios')
    jsonl_path = None
    jsonl_fh = None
    if enable_jsonl:
        try:
            os.makedirs(jsonl_dir, exist_ok=True)
            ts = datetime.datetime.utcnow().strftime('%Y%m%d_%H%M%S')
            jsonl_path = os.path.join(jsonl_dir, f"{name}_{ts}.jsonl")
            jsonl_fh = open(jsonl_path, 'w', encoding='utf-8')
        except Exception:
            jsonl_fh = None
    os.environ['ONT_MEMORY_STORE'] = '0'
    os.environ['ONT_SCENARIO_DISABLE_GEN'] = '1'
    system = OntogenSystem()
    steps = data.get('steps') or []
    if max_steps_cfg is not None and len(steps) > max_steps_cfg:
        steps = steps[:max_steps_cfg]
        if _struct_log:
            _struct_log.warning('scenario.steps.truncated', scenario=name, max=max_steps_cfg)
    for idx, step in enumerate(steps):
        observation = step.get('observation', '') or ''
        response_override = step.get('response_override')
        expect = step.get('expect') or {}
        tags = step.get('tags') or []
        before = _snapshot_state(system)
        step_violations: List[ExpectationViolation] = []
        try:
            if response_override is not None:
                system._update_internal_state(observation, response_override, '')  # noqa: SLF001
            elif allow_generation:
                resp = system.brain.think(observation, '', internal_state=system.internal_state)
                system._update_internal_state(observation, resp, '')  # noqa: SLF001
            else:
                system._update_internal_state(observation, '', '')  # noqa: SLF001
        except Exception as e:
            step_violations.append(ExpectationViolation('__runtime__', f'exception:{e.__class__.__name__}', None, None, None))
            if _struct_log:
                _struct_log.error('scenario.step.error', scenario=name, index=idx, err=str(e), tb=traceback.format_exc(limit=2))
        after = _snapshot_state(system)
        try:
            step_violations.extend(_validate_expectations(expect, before, after))
        except Exception as e:
            step_violations.append(ExpectationViolation('__expect__', f'exception:{e.__class__.__name__}', None, None, None))
        if step_violations:
            violations_total += len(step_violations)
            for v in step_violations:
                violations_keys.add(v.key)
        steps_executed += 1
        if jsonl_fh:
            try:
                record = {
                    'event': 'scenario.step',
                    'scenario': name,
                    'index': idx,
                    'observation_preview': observation[:80],
                    'state_before': before,
                    'state_after': after,
                    'deltas': {k: {'before': before.get(k), 'after': after.get(k), 'delta': (after.get(k)-before.get(k)) if (k in before and k in after) else None} for k in STATE_KEYS},
                    'expect_ok': (len(step_violations) == 0 and bool(expect)),
                    'expect_violations': [v.as_str() for v in step_violations],
                    'tags': tags,
                    'timestamp': datetime.datetime.utcnow().isoformat()+'Z'
                }
                jsonl_fh.write(json.dumps(record, ensure_ascii=False) + '\n')
            except Exception:
                pass
        if _struct_log:
            try:
                deltas = {}
                for k in STATE_KEYS:
                    if k in before or k in after:
                        b = before.get(k)
                        a = after.get(k)
                        if b is not None and a is not None:
                            deltas[k] = {'before': b, 'after': a, 'delta': round(a - b, 6)}
                _struct_log.info(
                    'scenario.step',
                    scenario=name,
                    index=idx,
                    observation_preview=observation[:80],
                    state_before=before,
                    state_after=after,
                    deltas=deltas,
                    expect_ok=(len(step_violations) == 0 and bool(expect)),
                    expect_violations=[v.as_str() for v in step_violations],
                    tags=tags,
                )
            except Exception:
                pass
    duration_ms = int((time.time() - t0) * 1000)
    summary = {
        'name': name,
        'steps': steps_executed,
        'violations_total': violations_total,
        'violations_keys': sorted(list(violations_keys)),
        'duration_ms': duration_ms,
    }
    if jsonl_fh:
        try:
            jsonl_fh.write(json.dumps({
                'event': 'scenario.summary',
                'scenario': name,
                'steps': steps_executed,
                'violations_total': violations_total,
                'violations_keys': sorted(list(violations_keys)),
                'duration_ms': duration_ms,
                'timestamp': datetime.datetime.utcnow().isoformat()+'Z'
            }, ensure_ascii=False) + '\n')
        except Exception:
            pass
        try:
            jsonl_fh.close()
        except Exception:
            pass
        if jsonl_path:
            summary['jsonl_path'] = jsonl_path
    if _struct_log:
        try:
            _struct_log.info(
                'scenario.summary',
                scenario=name,
                steps=steps_executed,
                violations_total=violations_total,
                violations_keys=sorted(list(violations_keys)),
                duration_ms=duration_ms,
            )
        except Exception:
            pass
    return summary


def run_scenarios(glob_pattern: str) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    for p in sorted(glob.glob(glob_pattern)):
        if not p.lower().endswith('.json'):
            continue
        results.append(run_scenario(p))
    return results

__all__ = ["run_scenario", "run_scenarios"]
