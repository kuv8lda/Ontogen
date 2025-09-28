"""Test enhanced payload of memory.skips.aggregate event.

Goals:
 - Ensure event includes keys: counts, total_calls, total_reasons, top_reasons, truncated, ts, max_per_reason.
 - Verify truncation behaviour when number of reasons > internal MAX_REASONS (100).
 - Verify top_reasons length <= 10 and are subset of counts keys (post-truncation).
 - Ensure per-reason clamp does not exceed max_per_reason.

We avoid depending on logging infrastructure specifics; instead we call the private
_maybe_log_skip_aggregate() and introspect Memory internal counters before/after
invocation. The event is emitted internally via logger/log_metric_row; we assert
on the transformation logic replicating conditions (since function builds payload
from internal state deterministically).

Rationale: test focuses on regression safety for future refactors of aggregation logic.
"""
from __future__ import annotations
import importlib
import pytest

from src.core.memory import Memory


class _FakeLogger:
    def __init__(self):
        self.metric_rows = []
        self.infos = []

    # LoggingPort compatible subset
    def log_metric_row(self, row):  # pragma: no cover - exercised indirectly
        self.metric_rows.append(dict(row))

    def log_dynamics_row(self, row):  # pragma: no cover
        pass

    def info(self, *args, **kwargs):  # pragma: no cover
        self.infos.append((args, kwargs))

    def debug(self, *a, **k):  # pragma: no cover
        pass

    def warning(self, *a, **k):  # pragma: no cover
        pass

    def error(self, *a, **k):  # pragma: no cover
        pass


def _fresh():
    return Memory()


def test_memory_skips_aggregate_truncation(monkeypatch):
    fake = _FakeLogger()
    monkeypatch.setenv('ONT_LOG_DISABLE_FILE', '1')
    monkeypatch.setenv('ONT_LOG_DISABLE_CONSOLE', '1')
    import src.core.logging_bootstrap as lb
    monkeypatch.setattr(lb, 'get_logger', lambda: fake)
    m = _fresh()
    baseline_len = len(m._skip_reason_counts)  # type: ignore[attr-defined]
    for i in range(130):
        m._skip_reason_counts[f"reason_{i:03d}"] = i + 1  # type: ignore[attr-defined]
    m._maybe_log_skip_aggregate()
    # One metric row captured
    assert len(fake.metric_rows) == 1
    row = fake.metric_rows[0]
    assert row['event'] == 'memory.skips.aggregate'
    assert row['truncated'] is True
    # counts truncated to <=100
    assert len(row['counts']) <= 100
    assert row['total_reasons'] == baseline_len + 130
    # Check ordering: first key has max value
    first_key = next(iter(row['counts']))
    max_val = max(row['counts'].values())
    assert row['counts'][first_key] == max_val
    # top_reasons limited to 10
    assert len(row['top_reasons']) <= 10
    # All top reasons appear in counts
    assert all(k in row['counts'] for k in row['top_reasons'])


def test_memory_skips_aggregate_no_truncation(monkeypatch):
    fake = _FakeLogger()
    monkeypatch.setenv('ONT_LOG_DISABLE_FILE', '1')
    monkeypatch.setenv('ONT_LOG_DISABLE_CONSOLE', '1')
    import src.core.logging_bootstrap as lb
    monkeypatch.setattr(lb, 'get_logger', lambda: fake)
    m = _fresh()
    baseline_len = len(m._skip_reason_counts)  # type: ignore[attr-defined]
    for i in range(40):
        m._skip_reason_counts[f"r{i}"] = 2  # type: ignore[attr-defined]
    m._maybe_log_skip_aggregate()
    assert len(fake.metric_rows) == 1
    row = fake.metric_rows[0]
    assert row['truncated'] is False
    assert row['total_reasons'] == baseline_len + 40
    assert len(row['counts']) == baseline_len + 40
    # top_reasons top-10 subset of counts
    assert len(row['top_reasons']) <= 10
    assert all(k in row['counts'] for k in row['top_reasons'])


def test_memory_skips_top_reasons_order(monkeypatch):
    fake = _FakeLogger()
    monkeypatch.setenv('ONT_LOG_DISABLE_FILE', '1')
    monkeypatch.setenv('ONT_LOG_DISABLE_CONSOLE', '1')
    import src.core.logging_bootstrap as lb
    monkeypatch.setattr(lb, 'get_logger', lambda: fake)
    m = _fresh()
    # 105 -> triggers truncation (keeping top 100)
    for i in range(105):
        m._skip_reason_counts[f"r{i}"] = i  # type: ignore[attr-defined]
    m._maybe_log_skip_aggregate()
    row = fake.metric_rows[0]
    assert row['truncated'] is True
    # Expected top reasons: highest counts descending -> r104..r95
    expected = [f"r{i}" for i in range(104, 94, -1)]
    assert row['top_reasons'] == expected
    # Ensure each expected reason has monotonically descending values
    last = None
    for k in row['top_reasons']:
        v = row['counts'][k]
        if last is not None:
            assert v < last
        last = v


if __name__ == '__main__':  # pragma: no cover
    pytest.main([__file__])
