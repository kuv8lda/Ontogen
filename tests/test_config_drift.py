"""Tests for config_drift module."""
import os
import pytest
from src.core.config_drift import capture_baseline, check_drift, get_baseline_hash, reset_baseline


@pytest.fixture(autouse=True)
def reset_state():
    """Сбрасывает baseline перед каждым тестом."""
    reset_baseline()
    yield
    reset_baseline()


def test_capture_baseline():
    """Baseline захватывается и возвращает хеш."""
    h = capture_baseline()
    assert h is not None
    assert len(h) == 64
    assert get_baseline_hash() == h


def test_check_drift_no_baseline():
    """check_drift возвращает False если baseline не захвачен."""
    assert check_drift() is False


def test_check_drift_no_change():
    """check_drift возвращает False если конфигурация не изменилась."""
    capture_baseline()
    assert check_drift() is False


def test_check_drift_detected(monkeypatch):
    """check_drift возвращает True при изменении env."""
    monkeypatch.setenv('ONT_GEN_MAPPING_V2', '0')
    capture_baseline()
    monkeypatch.setenv('ONT_GEN_MAPPING_V2', '1')
    assert check_drift() is True


def test_multiple_keys_drift(monkeypatch):
    """Drift обнаруживается при изменении любого из отслеживаемых ключей."""
    monkeypatch.setenv('SEMANTIC_NOVELTY_ALPHA', '0.6')
    capture_baseline()
    monkeypatch.setenv('SEMANTIC_NOVELTY_ALPHA', '0.7')
    assert check_drift() is True


def test_untracked_key_no_drift(monkeypatch):
    """Изменение неотслеживаемого ключа не вызывает drift."""
    capture_baseline()
    monkeypatch.setenv('UNTRACKED_KEY', 'value')
    assert check_drift() is False


def test_baseline_hash_stable():
    """Baseline хеш стабилен при повторных вызовах без изменений."""
    h1 = capture_baseline()
    h2 = capture_baseline()
    assert h1 == h2
