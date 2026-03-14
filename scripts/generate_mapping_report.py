"""Generate statistical report comparing V1 vs V2 mapping (T-P4-041).

Usage:
    python scripts/generate_mapping_report.py [--samples N] [--output PATH]

Generates:
    - Statistical comparison of V1 vs V2 parameter mapping
    - Delta distributions (temperature, top_p, top_k)
    - JSON report with mean/max/std deltas
"""
import argparse
import json
import random
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.genparam_utils import map_state_v1, map_state_v2


def generate_random_state():
    """Generate random internal state for testing."""
    return {
        'arousal': random.uniform(0.0, 1.0),
        'curiosity': random.uniform(0.0, 1.0),
        'valence': random.uniform(0.0, 1.0),
        'mood': random.uniform(0.0, 1.0),
        'trust': random.uniform(0.0, 1.0),
        'dopamine_spike': random.uniform(0.0, 0.5),
    }


def compute_deltas(base_params, n_samples=100, seed=42):
    """Compute deltas between V1 and V2 mappings."""
    random.seed(seed)
    
    deltas = {
        'temperature': [],
        'top_p': [],
        'top_k': [],
    }
    
    for _ in range(n_samples):
        state = generate_random_state()
        v1 = map_state_v1(base_params, state)
        v2 = map_state_v2(base_params, state)
        
        deltas['temperature'].append(abs(v1.get('temperature', 0.7) - v2.get('temperature', 0.7)))
        deltas['top_p'].append(abs(v1.get('top_p', 0.9) - v2.get('top_p', 0.9)))
        deltas['top_k'].append(abs(v1.get('top_k', 50) - v2.get('top_k', 50)))
    
    return deltas


def compute_stats(values):
    """Compute mean, max, min, std for a list of values."""
    import math
    
    if not values:
        return {'mean': 0.0, 'max': 0.0, 'min': 0.0, 'std': 0.0}
    
    mean = sum(values) / len(values)
    variance = sum((v - mean) ** 2 for v in values) / len(values)
    std = math.sqrt(variance)
    
    return {
        'mean': round(mean, 6),
        'max': round(max(values), 6),
        'min': round(min(values), 6),
        'std': round(std, 6),
    }


def generate_report(n_samples=100, seed=42):
    """Generate full statistical report."""
    base_params = {
        'temperature': 0.7,
        'top_p': 0.9,
        'top_k': 50,
    }
    
    deltas = compute_deltas(base_params, n_samples, seed)
    
    report = {
        'metadata': {
            'n_samples': n_samples,
            'seed': seed,
            'base_params': base_params,
        },
        'deltas': {
            'temperature': compute_stats(deltas['temperature']),
            'top_p': compute_stats(deltas['top_p']),
            'top_k': compute_stats(deltas['top_k']),
        },
        'boundaries': {
            'temperature': {
                'documented_max': 2.0,
                'actual_max': round(max(deltas['temperature']), 6),
                'within_bounds': max(deltas['temperature']) < 2.0,
            },
            'top_p': {
                'documented_max': 0.3,
                'actual_max': round(max(deltas['top_p']), 6),
                'within_bounds': max(deltas['top_p']) < 0.3,
            },
            'top_k': {
                'documented_max': 100,
                'actual_max': round(max(deltas['top_k']), 6),
                'within_bounds': max(deltas['top_k']) < 100,
            },
        },
    }
    
    return report


def print_report(report):
    """Print report in human-readable format."""
    print("=" * 60)
    print("Mapping V1 vs V2 Statistical Report (T-P4-041)")
    print("=" * 60)
    print(f"\nSamples: {report['metadata']['n_samples']}")
    print(f"Seed: {report['metadata']['seed']}")
    print(f"Base params: {report['metadata']['base_params']}")
    
    print("\n" + "-" * 60)
    print("Delta Statistics:")
    print("-" * 60)
    
    for param, stats in report['deltas'].items():
        print(f"\n{param.upper()}:")
        print(f"  Mean delta:  {stats['mean']:.6f}")
        print(f"  Max delta:   {stats['max']:.6f}")
        print(f"  Min delta:   {stats['min']:.6f}")
        print(f"  Std delta:   {stats['std']:.6f}")
    
    print("\n" + "-" * 60)
    print("Boundary Validation:")
    print("-" * 60)
    
    for param, bounds in report['boundaries'].items():
        status = "PASS" if bounds['within_bounds'] else "FAIL"
        print(f"\n{param.upper()}: {status}")
        print(f"  Documented max: {bounds['documented_max']}")
        print(f"  Actual max:     {bounds['actual_max']}")
    
    print("\n" + "=" * 60)


def main():
    parser = argparse.ArgumentParser(description='Generate V1 vs V2 mapping statistical report')
    parser.add_argument('--samples', type=int, default=100, help='Number of random samples (default: 100)')
    parser.add_argument('--seed', type=int, default=42, help='Random seed (default: 42)')
    parser.add_argument('--output', type=str, help='Output JSON file path (optional)')
    
    args = parser.parse_args()
    
    report = generate_report(n_samples=args.samples, seed=args.seed)
    
    print_report(report)
    
    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        print(f"\nReport saved to: {output_path}")


if __name__ == '__main__':
    main()
