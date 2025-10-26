#!/usr/bin/env python3
"""Dump current internal state and last unified metric.

Usage:
    python scripts/dump_state.py [--format json|table] [--output FILE]
"""
import argparse
import json
import sys
import os
from pathlib import Path


def read_last_unified_metric(metrics_file='logs/metrics_state.jsonl'):
    """Read last line from unified metrics JSONL."""
    try:
        path = Path(metrics_file)
        if not path.exists():
            return None
        
        with open(path, 'r', encoding='utf-8') as f:
            last_line = None
            for line in f:
                line = line.strip()
                if line:
                    last_line = line
            
            if last_line:
                return json.loads(last_line)
    except Exception as e:
        print(f"Warning: Failed to read metrics: {e}", file=sys.stderr)
    return None


def get_current_state():
    """Get current internal_state from running system or last metric."""
    # Try to get from last unified metric
    metric = read_last_unified_metric()
    if metric:
        state = {}
        # Extract state_after if available
        if 'state_after' in metric:
            state = metric['state_after']
        else:
            # Fallback: extract individual fields
            for key in ['trust', 'valence', 'curiosity', 'mood', 'arousal']:
                if key in metric:
                    state[key] = metric[key]
        
        # Add metadata
        state['_step'] = metric.get('step')
        state['_timestamp'] = metric.get('ts')
        state['_novelty'] = metric.get('novelty')
        state['_sentiment'] = metric.get('sentiment')
        state['_surprise'] = metric.get('surprise')
        
        return state
    
    return None


def format_table(state):
    """Format state as ASCII table."""
    if not state:
        return "No state available"
    
    lines = []
    lines.append("=" * 50)
    lines.append("INTERNAL STATE SNAPSHOT")
    lines.append("=" * 50)
    
    # Core state
    lines.append("\nCore State:")
    lines.append("-" * 50)
    for key in ['trust', 'valence', 'curiosity', 'mood', 'arousal']:
        if key in state:
            val = state[key]
            if isinstance(val, (int, float)):
                lines.append(f"  {key:12s}: {val:6.3f}")
            else:
                lines.append(f"  {key:12s}: {val}")
    
    # Metadata
    lines.append("\nMetadata:")
    lines.append("-" * 50)
    for key in ['_step', '_timestamp', '_novelty', '_sentiment', '_surprise']:
        if key in state:
            val = state[key]
            label = key[1:]  # remove underscore
            if isinstance(val, (int, float)):
                lines.append(f"  {label:12s}: {val}")
            else:
                lines.append(f"  {label:12s}: {val}")
    
    lines.append("=" * 50)
    return "\n".join(lines)


def format_json(state):
    """Format state as JSON."""
    if not state:
        return json.dumps({"error": "No state available"}, indent=2)
    return json.dumps(state, indent=2)


def main():
    parser = argparse.ArgumentParser(description='Dump current internal state')
    parser.add_argument('--format', choices=['json', 'table'], default='table',
                        help='Output format (default: table)')
    parser.add_argument('--output', type=str, help='Output file (default: stdout)')
    
    args = parser.parse_args()
    
    # Get state
    state = get_current_state()
    
    # Format
    if args.format == 'json':
        output = format_json(state)
    else:
        output = format_table(state)
    
    # Write
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(output)
        print(f"State dumped to {args.output}", file=sys.stderr)
    else:
        print(output)
    
    return 0 if state else 1


if __name__ == '__main__':
    sys.exit(main())
