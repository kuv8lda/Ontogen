"""Export metrics snapshot with percentiles (T-P3-040).

Aggregates metrics from logs/metrics_state.jsonl and exports percentiles
for external visualization/dashboards.

Usage:
    python scripts/export_metrics_snapshot.py [--window N] [--output FILE]
"""
import json
import argparse
from pathlib import Path
from typing import List, Dict, Any
import statistics


def load_metrics(path: Path, window: int) -> List[Dict[str, Any]]:
    """Load last N lines from metrics JSONL."""
    if not path.exists():
        return []
    
    lines = []
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    lines.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    
    return lines[-window:] if window > 0 else lines


def compute_percentiles(values: List[float]) -> Dict[str, float]:
    """Compute p50, p95, p99 percentiles."""
    if not values:
        return {'p50': None, 'p95': None, 'p99': None}
    
    sorted_vals = sorted(values)
    n = len(sorted_vals)
    
    def percentile(p: float) -> float:
        k = (n - 1) * p
        f = int(k)
        c = f + 1 if f < n - 1 else f
        return sorted_vals[f] + (k - f) * (sorted_vals[c] - sorted_vals[f])
    
    return {
        'p50': percentile(0.50),
        'p95': percentile(0.95),
        'p99': percentile(0.99),
    }


def aggregate_metrics(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Aggregate metrics into percentiles."""
    metrics = {
        'novelty': [],
        'sentiment': [],
        'curiosity': [],
        'surprise': [],
        'trust': [],
        'valence': [],
        'arousal': [],
        'mood': [],
        'dopamine_spike': [],
        'prediction_error': [],
    }
    
    for rec in records:
        for key in metrics:
            val = rec.get(key)
            if val is not None and isinstance(val, (int, float)):
                metrics[key].append(float(val))
    
    result = {}
    for key, values in metrics.items():
        result[key] = compute_percentiles(values)
    
    return result


def export_snapshot(window: int, output: Path | None = None) -> Dict[str, Any]:
    """Export metrics snapshot."""
    metrics_path = Path('logs/metrics_state.jsonl')
    records = load_metrics(metrics_path, window)
    
    if not records:
        snapshot = {
            'window': window,
            'records_found': 0,
            'metrics': {},
            'error': 'no_data'
        }
    else:
        aggregated = aggregate_metrics(records)
        snapshot = {
            'window': window,
            'records_found': len(records),
            'metrics': aggregated,
        }
    
    if output:
        with open(output, 'w', encoding='utf-8') as f:
            json.dump(snapshot, f, indent=2, ensure_ascii=False)
    
    return snapshot


def main():
    parser = argparse.ArgumentParser(description='Export metrics snapshot with percentiles')
    parser.add_argument('--window', type=int, default=100, help='Number of last steps to aggregate (default: 100)')
    parser.add_argument('--output', type=str, help='Output JSON file (default: stdout)')
    parser.add_argument('--format', choices=['json', 'compact'], default='json', help='Output format')
    
    args = parser.parse_args()
    
    output_path = Path(args.output) if args.output else None
    snapshot = export_snapshot(args.window, output_path)
    
    if not args.output:
        if args.format == 'compact':
            print(json.dumps(snapshot, ensure_ascii=False))
        else:
            print(json.dumps(snapshot, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
