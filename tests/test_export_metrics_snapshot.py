"""Tests for export_metrics_snapshot.py (T-P3-040)."""
import json
import pytest
from pathlib import Path
from scripts.export_metrics_snapshot import (
    load_metrics,
    compute_percentiles,
    aggregate_metrics,
    export_snapshot,
)


def test_compute_percentiles_empty():
    """Empty list returns None percentiles."""
    result = compute_percentiles([])
    assert result == {'p50': None, 'p95': None, 'p99': None}


def test_compute_percentiles_single():
    """Single value returns same for all percentiles."""
    result = compute_percentiles([0.5])
    assert result['p50'] == 0.5
    assert result['p95'] == 0.5
    assert result['p99'] == 0.5


def test_compute_percentiles_ordered():
    """Percentiles computed correctly for ordered values."""
    values = [float(i) for i in range(1, 101)]  # 1..100
    result = compute_percentiles(values)
    
    assert 49 <= result['p50'] <= 51  # median ~50
    assert 94 <= result['p95'] <= 96  # 95th ~95
    assert 98 <= result['p99'] <= 100  # 99th ~99


def test_aggregate_metrics_empty():
    """Empty records return empty percentiles."""
    result = aggregate_metrics([])
    assert 'novelty' in result
    assert result['novelty'] == {'p50': None, 'p95': None, 'p99': None}


def test_aggregate_metrics_valid():
    """Valid records aggregate correctly."""
    records = [
        {'novelty': 0.5, 'curiosity': 0.6},
        {'novelty': 0.7, 'curiosity': 0.8},
        {'novelty': 0.9, 'curiosity': 1.0},
    ]
    result = aggregate_metrics(records)
    
    assert result['novelty']['p50'] == 0.7
    assert result['curiosity']['p50'] == 0.8


def test_aggregate_metrics_ignores_none():
    """None values are ignored in aggregation."""
    records = [
        {'novelty': 0.5, 'curiosity': None},
        {'novelty': None, 'curiosity': 0.8},
        {'novelty': 0.9, 'curiosity': 1.0},
    ]
    result = aggregate_metrics(records)
    
    # Only 2 novelty values: 0.5, 0.9
    assert result['novelty']['p50'] == 0.7  # median of [0.5, 0.9]
    # Only 2 curiosity values: 0.8, 1.0
    assert result['curiosity']['p50'] == 0.9  # median of [0.8, 1.0]


def test_export_snapshot_format(tmp_path):
    """Snapshot has correct format."""
    # Create fake metrics file
    metrics_file = tmp_path / 'metrics_state.jsonl'
    with open(metrics_file, 'w', encoding='utf-8') as f:
        for i in range(10):
            f.write(json.dumps({'novelty': 0.5 + i * 0.05, 'step': i}) + '\n')
    
    # Mock load_metrics to use tmp file
    import scripts.export_metrics_snapshot as module
    original_path = Path('logs/metrics_state.jsonl')
    module.Path = lambda x: metrics_file if x == 'logs/metrics_state.jsonl' else tmp_path / x
    
    output_file = tmp_path / 'snapshot.json'
    snapshot = export_snapshot(window=10, output=output_file)
    
    assert 'window' in snapshot
    assert 'records_found' in snapshot
    assert 'metrics' in snapshot
    assert snapshot['window'] == 10
    assert snapshot['records_found'] == 10
    
    # Check output file
    assert output_file.exists()
    with open(output_file, 'r', encoding='utf-8') as f:
        loaded = json.load(f)
    assert loaded == snapshot


def test_export_snapshot_no_data(tmp_path):
    """Snapshot handles missing data gracefully."""
    import scripts.export_metrics_snapshot as module
    module.Path = lambda x: tmp_path / 'nonexistent.jsonl' if x == 'logs/metrics_state.jsonl' else tmp_path / x
    
    snapshot = export_snapshot(window=100, output=None)
    
    assert snapshot['records_found'] == 0
    assert snapshot['error'] == 'no_data'
    assert snapshot['metrics'] == {}
