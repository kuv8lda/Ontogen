"""Scenario heatmap visualization (Phase 1)

Usage:
  python -m scripts.visualize.scenario_heatmap --jsonl logs/scenarios/trust_recovery_basic_*.jsonl --out out/vis/trust_basic

Values: бережность (fail-soft), устойчивость (NaN/None → серый), прозрачность (фиксированный контракт ScenarioVisualizationData).
"""
import argparse, json, os, glob
from typing import List, Dict, Any
import numpy as np
import matplotlib.pyplot as plt

STATE_KEYS = ["trust", "valence", "curiosity", "arousal", "mood"]


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="Scenario heatmap visualizer")
    p.add_argument("--jsonl", required=True, help="Path or glob to scenario JSONL file(s)")
    p.add_argument("--out", required=True, help="Output file prefix (no extension)")
    p.add_argument("--no-delta", action="store_true", help="Do not plot delta subplot")
    p.add_argument("--cmap", default="viridis", help="Colormap (default: viridis)")
    p.add_argument("--width", type=int, default=1200, help="Figure width px")
    p.add_argument("--height", type=int, default=600, help="Figure height px")
    return p.parse_args(argv)


def load_scenario_jsonl(path: str) -> Dict[str, Any]:
    steps = []
    violations = []
    name = None
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            if obj.get('event') == 'scenario.step':
                steps.append(obj)
                name = obj.get('scenario', name)
                # violations
                for v in obj.get('expect_violations', []):
                    # v: "key:rule (b=... a=... d=...)"
                    key = v.split(':',1)[0] if ':' in v else v
                    violations.append({'step': obj.get('index'), 'key': key, 'rule': v})
            elif obj.get('event') == 'scenario.summary':
                # meta info
                pass
    return {'name': name, 'steps': steps, 'violations': violations}


def build_heatmap(data: Dict[str, Any], out_prefix: str, cmap: str = 'viridis', width: int = 1200, height: int = 600, plot_delta: bool = True):
    steps = data['steps']
    n_steps = len(steps)
    vars = STATE_KEYS
    mat = np.full((len(vars), n_steps), np.nan)
    deltas = np.full((len(vars), n_steps), np.nan)
    for c, step in enumerate(steps):
        sa = step.get('state_after', {})
        sb = step.get('state_before', {})
        for r, var in enumerate(vars):
            v = sa.get(var)
            if v is not None:
                mat[r, c] = float(v)
            # delta
            b = sb.get(var)
            if v is not None and b is not None:
                deltas[r, c] = float(v) - float(b)
    fig, ax = plt.subplots(figsize=(width/100, height/100))
    im = ax.imshow(mat, vmin=0, vmax=1, cmap=cmap, aspect='auto')
    # Missing values overlay (gray)
    for r in range(mat.shape[0]):
        for c in range(mat.shape[1]):
            if np.isnan(mat[r,c]):
                ax.add_patch(plt.Rectangle((c-0.5, r-0.5), 1,1, fill=True, color='#888888', alpha=0.3))
    # Violations
    for v in data['violations']:
        if v['key'] in vars and 0 <= v['step'] < n_steps:
            rr = vars.index(v['key'])
            cc = v['step']
            ax.text(cc, rr, '✕', ha='center', va='center', color='#d62728', fontsize=10, fontweight='bold')
    ax.set_xticks(range(n_steps))
    ax.set_xticklabels(range(n_steps), rotation=45 if n_steps > 10 else 0)
    ax.set_yticks(range(len(vars)))
    ax.set_yticklabels(vars)
    fig.colorbar(im, ax=ax, label='Value (0..1)')
    ax.set_title(f"Scenario: {data['name']}")
    fig.tight_layout()
    fig.savefig(f"{out_prefix}_heatmap.png", dpi=150)
    plt.close(fig)
    # Delta subplot
    if plot_delta:
        fig2, ax2 = plt.subplots(figsize=(width/100, 2+0.4*len(vars)))
        for r, var in enumerate(vars):
            ax2.plot(range(n_steps), deltas[r], label=var, alpha=0.7)
        ax2.axhline(0, color='gray', lw=0.8)
        ax2.set_xlabel('Step')
        ax2.set_ylabel('Delta (after-before)')
        ax2.set_title('State delta per step')
        ax2.legend()
        fig2.tight_layout()
        fig2.savefig(f"{out_prefix}_deltas.png", dpi=150)
        plt.close(fig2)


def main(argv=None):
    args = parse_args(argv)
    files = glob.glob(args.jsonl)
    if not files:
        print(f"No JSONL files found for pattern: {args.jsonl}")
        return 1
    # Use the first file (Phase 1: single scenario)
    data = load_scenario_jsonl(files[0])
    build_heatmap(data, args.out, cmap=args.cmap, width=args.width, height=args.height, plot_delta=not args.no_delta)
    print(f"Wrote heatmap to {args.out}_heatmap.png")
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
