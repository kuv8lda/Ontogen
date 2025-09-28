"""Tests for provider reason normalization mapping.

Covers mapping of internal provider reasons to external normalized codes.
We simulate a service returning various reasons with and without value.
"""
from __future__ import annotations
import pytest
import src.core.core as core_mod
from src.core.core import OntogenSystem
from src.core.surprisal_reasons import normalize_provider_reason, PROVIDER_REASON_MAP

class _FakeLogger:
    def __init__(self):
        self.infos = []
        self.warnings = []
        self.errors = []
    def info(self, msg, **kw):
        self.infos.append((msg, kw))
    def warning(self, msg, **kw):  # pragma: no cover
        self.warnings.append((msg, kw))
    def error(self, msg, **kw):  # pragma: no cover
        self.errors.append((msg, kw))
    def log_metric_row(self, row):  # pragma: no cover
        pass
    def log_dynamics_row(self, row):  # pragma: no cover
        pass

@pytest.fixture()
def fake_logger(monkeypatch):
    fl = _FakeLogger()
    monkeypatch.setattr(core_mod, '_struct_log', fl, raising=False)
    return fl

def _extract(events, name):
    return [kw for msg, kw in events if msg == name]

@pytest.mark.parametrize('provider_reason', list(PROVIDER_REASON_MAP.keys()) + ['unknown_reason'])
def test_provider_reason_normalization(fake_logger, provider_reason):
    sys = OntogenSystem()
    class Svc:
        def compute(self, tokens, logprobs):
            # Return value only for 'ok' to simulate successful surprisal extraction
            val = 0.42 if provider_reason == 'ok' else None
            return {'value': val, 'source': 'svc', 'reason': provider_reason}
    sys._surprisal_service = Svc()
    sys._acquire_surprise()
    norm = normalize_provider_reason(provider_reason)
    if provider_reason == 'ok':
        # If normalized reason not 'ok', expect surprisal.normalized event
        rows_norm = _extract(fake_logger.infos, 'surprisal.normalized')
        if norm != 'ok':
            assert any(r.get('reason') == norm and r.get('original_reason') == provider_reason for r in rows_norm)
        # No unavailability expected when value present
        unavail = _extract(fake_logger.infos, 'surprisal.unavailable')
        assert not unavail
    else:
        # Should log unavailability with original reason
        unavail = _extract(fake_logger.infos, 'surprisal.unavailable')
        assert any(r.get('original_reason') == provider_reason for r in unavail)
        # norm_reason field present
        assert any('norm_reason' in r for r in unavail)

if __name__ == '__main__':  # pragma: no cover
    import pytest
    pytest.main([__file__])
