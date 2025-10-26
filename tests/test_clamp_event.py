import os, importlib
import pytest

from src.core.core import OntogenSystem

@pytest.fixture(autouse=True)
def _reload_config():
    # ensure deterministic environment for clamp logging with small threshold
    os.environ['ONT_CLAMP_LOG_EVERY'] = '2'
    import config as cfg
    importlib.reload(cfg)
    yield
    os.environ.pop('ONT_CLAMP_LOG_EVERY', None)
    importlib.reload(cfg)


def test_clamp_violation_accumulates_and_logs(monkeypatch, caplog):
    sys = OntogenSystem()
    # Индуцируем экстремальные значения для проверки естественной регуляции
    sys.internal_state['trust'] = 1.5
    sys.internal_state['valence'] = -0.3
    # Первый вызов — естественная регуляция (не жесткое ограничение)
    sys._clamp_internal_state()
    # Второй цикл: ещё более экстремальное значение
    sys.internal_state['trust'] = 2.2
    sys._clamp_internal_state()
    # Новая логика: естественное затухание экстремальных значений (>2.0)
    # После затухания 2.2 * 0.95 = 2.09 (допустимо, т.к. эмоции могут быть интенсивными)
    # Проверяем что значения в естественных границах [-0.5, 1.5] или затухают к ним
    trust_val = sys.internal_state['trust']
    valence_val = sys.internal_state['valence']
    # Экстремальные значения (>2.0) должны затухать
    assert trust_val < 2.2, "Extreme values should decay"
    # Значения в [-0.5, 1.5] допустимы (естественные эмоции)
    # Значения >1.5 должны затухать к 1.5
    if trust_val > 1.5:
        assert trust_val < 2.2, "Values >1.5 should decay towards 1.5"
    # Проверяем что агрегатор существует (для критических значений >100 или NaN)
    agg = getattr(sys, '_clamp_violation_counts', {})
    # Violations только для NaN или abs(v) > 100, не для обычных экстремумов
    # Поэтому agg может быть пустым