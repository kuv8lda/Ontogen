"""Tests for standardized surprisal reason codes.

Scenarios:
 1. No service and backend has no last_surprise -> expect surprisal.unavailable reason NO_SERVICE_BACKEND_EMPTY.
 2. Service returns result without value -> SERVICE_NO_VALUE.
 3. Service raises exception -> SERVICE_EXCEPTION.
 4. Missing tokens/logprobs path -> MISSING_TOKENS warning.

We monkeypatch get_logger to capture structured rows.
"""
from __future__ import annotations
import types
import pytest

from src.core.surprisal_reasons import (
    NO_SERVICE_BACKEND_EMPTY,
    SERVICE_NO_VALUE,
    SERVICE_EXCEPTION,
    MISSING_TOKENS,
)
import src.core.core as core_mod
from src.core.core import OntogenSystem


class _FakeLogger:
    def __init__(self):
        self.metric_rows = []
        self.infos = []
        self.warnings = []
        self.errors = []

    def log_metric_row(self, row):  # pragma: no cover
        self.metric_rows.append(dict(row))

    def log_dynamics_row(self, row):  # pragma: no cover
        pass

    def info(self, msg, **kw):
        self.infos.append((msg, kw))

    def warning(self, msg, **kw):
        self.warnings.append((msg, kw))

    def error(self, msg, **kw):
        self.errors.append((msg, kw))


@pytest.fixture()
def fake_logger(monkeypatch):
    fl = _FakeLogger()
    # Подменяем модульный _struct_log до создания системы
    monkeypatch.setattr(core_mod, '_struct_log', fl, raising=False)
    return fl


def _extract(events, name):
    return [kw for msg, kw in events if msg == name]


def test_surprisal_no_service_backend_empty(fake_logger):
    sys = OntogenSystem()
    # Ensure backend has no last_surprise
    if hasattr(sys.brain, 'last_surprise'):
        try:
            delattr(sys.brain, 'last_surprise')
        except Exception:
            pass
    sys._acquire_surprise()
    rows = _extract(fake_logger.infos, 'surprisal.unavailable')
    assert any(r.get('reason') == NO_SERVICE_BACKEND_EMPTY for r in rows)


def test_surprisal_service_no_value(fake_logger, monkeypatch):
    sys = OntogenSystem()
    class Svc:
        def compute(self, tokens, logprobs):
            return {'source': 'svc', 'reason': 'custom_reason'}  # no value
    sys._surprisal_service = Svc()
    sys._acquire_surprise()
    rows = _extract(fake_logger.infos, 'surprisal.unavailable')
    assert any(r.get('reason') in ('custom_reason', SERVICE_NO_VALUE) for r in rows)


def test_surprisal_service_exception(fake_logger):
    sys = OntogenSystem()
    class Svc:
        def compute(self, tokens, logprobs):  # noqa: D401
            raise RuntimeError('boom')
    sys._surprisal_service = Svc()
    sys._acquire_surprise()
    errs = _extract(fake_logger.errors, 'update.surprise.error')
    assert any(r.get('reason') == SERVICE_EXCEPTION for r in errs)


def test_surprisal_missing_tokens(fake_logger, monkeypatch):
    sys = OntogenSystem()
    class Svc:
        def compute(self, tokens, logprobs):
            return {'value': 0.5, 'source': 'svc'}
    sys._surprisal_service = Svc()
    # Remove tokens and logprobs from brain if present
    for attr in ('last_generated_tokens', 'last_token_logprobs'):
        if hasattr(sys.brain, attr):
            try:
                delattr(sys.brain, attr)
            except Exception:
                pass
    sys._acquire_surprise()
    warns = _extract(fake_logger.warnings, 'surprise.missing_tokens')
    assert any(w.get('reason') == MISSING_TOKENS for w in warns)

if __name__ == '__main__':  # pragma: no cover
    import pytest
    pytest.main([__file__])
