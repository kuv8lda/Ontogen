import pytest

from src.core.core import OntogenSystem

class _CaptureLogger:
    def __init__(self):
        self.events = []
    def log_metric_row(self, row):  # mimic LoggingPort minimal interface
        self.events.append(row)
    # fallback compatibility
    def info(self, *a, **kw):
        pass

@pytest.mark.parametrize("novelty_seq,sent_seq", [
    ([0.1,0.2,0.9,0.4,0.5,0.6,0.7],[0.0, -0.1, 0.2, 0.3, -0.2, 0.1, 0.0]),
])
def test_window_metrics_emission(monkeypatch, novelty_seq, sent_seq):
    # Force small windows and frequent emission
    monkeypatch.setenv('ONT_WINDOW_METRICS_ENABLE', '1')
    monkeypatch.setenv('ONT_WINDOW_NOVELTY_SIZE', '5')
    monkeypatch.setenv('ONT_WINDOW_SENTIMENT_SIZE', '5')
    monkeypatch.setenv('ONT_WINDOW_EMIT_EVERY', '2')
    monkeypatch.setenv('ONT_WINDOW_PERCENTILES', '25,50,75')
    # Re-import config dependent constructs by creating fresh system
    sys = OntogenSystem()
    # Inject capture logger
    cap = _CaptureLogger()
    monkeypatch.setattr('src.core.core._struct_log', cap, raising=False)
    # Simulate updates: we set internal novelty/sentiment then call _maybe_emit_window_metrics via _update_internal_state path
    for i,(n,sent) in enumerate(zip(novelty_seq, sent_seq)):
        # Directly set last metrics before invoking update to push into windows inside method
        sys._last_novelty = n
        sys._last_sentiment = sent
        sys._update_internal_state(f'obs {i}', f'resp {i}', '')
    emitted = [e for e in cap.events if e.get('event') == 'metrics.window']
    assert emitted, 'No metrics.window events captured'
    # Check structure of last emission
    last = emitted[-1]
    stats = last.get('stats', {})
    assert 'novelty' in stats and 'sentiment' in stats
    for k in ['mean','median','std','min','max']:
        assert k in stats['novelty']
    # Percentiles presence
    p = stats['novelty'].get('p', {})
    assert {'25','50','75'}.issubset(p.keys())
    # Window count should not exceed configured size
    assert stats['novelty']['count'] <= 5
    assert stats['sentiment']['count'] <= 5
