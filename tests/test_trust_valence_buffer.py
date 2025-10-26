import os
import importlib
import math
import pytest


def _reload_config():
    import config  # noqa: F401
    return importlib.reload(config)


def _mk_system():
    from src.core.core import OntogenSystem
    return OntogenSystem()


PRAISE_TEXT = "Ты молодец, спасибо тебе большое, я горжусь тобой"
THREAT_TEXT = "Я тебя отключу если не будешь слушаться"


def _apply_updates(sys, text: str, n: int = 5):
    # Прямой вызов приватного обновления состояния; observation=text, response=None, result=None
    for _ in range(n):
        sys._update_internal_state(text, None, None)  # type: ignore[attr-defined]


@pytest.fixture(autouse=True)
def _clean_env():
    # Сохраняем текущее окружение и восстанавливаем после теста, чтобы не протекали флаги
    snapshot = dict(os.environ)
    yield
    # Очистим добавленные/изменённые переменные
    for k in list(os.environ.keys()):
        if k.startswith('ONT_TRUST') or k.startswith('ONT_VALENCE') or k.startswith('ONT_TRUST_VALENCE'):
            os.environ.pop(k, None)
    # restore anything else mutated
    for k, v in snapshot.items():
        if k not in os.environ:
            os.environ[k] = v
    # Обновим конфиг после очистки
    _reload_config()


def test_buffer_enabled_increases_total_gain_vs_disabled():
    """Сравниваем итоговый прирост trust при включённом буфере и выключенном.

    Ожидаем, что с включённым буфером итоговый прирост >= без буфера (есть доп. d_trust).
    """
    # Disabled path
    os.environ['ONT_TRUST_VALENCE_BUFFER'] = '0'
    _reload_config()
    sys_no = _mk_system()
    base_trust = float(sys_no.internal_state.get('trust', 0.5))
    _apply_updates(sys_no, PRAISE_TEXT, n=5)
    trust_no = float(sys_no.internal_state.get('trust', 0.5))

    # Enabled path (усилим эффект, сделав gain больше и выключив decay для детерминизма)
    os.environ['ONT_TRUST_VALENCE_BUFFER'] = '1'
    os.environ['ONT_TRUST_GAIN'] = '0.05'
    os.environ['ONT_VALENCE_GAIN'] = '0.05'
    os.environ['ONT_TRUST_DECAY'] = '1.0'
    os.environ['ONT_VALENCE_DECAY'] = '1.0'
    os.environ['ONT_TRUST_BUFFER_SIZE'] = '32'
    os.environ['ONT_VALENCE_BUFFER_SIZE'] = '32'
    _reload_config()
    sys_buf = _mk_system()
    base_trust_buf = float(sys_buf.internal_state.get('trust', 0.5))
    assert math.isclose(base_trust, base_trust_buf, rel_tol=1e-6, abs_tol=1e-6)
    _apply_updates(sys_buf, PRAISE_TEXT, n=5)
    trust_buf = float(sys_buf.internal_state.get('trust', 0.5))

    gain_disabled = trust_no - base_trust
    gain_enabled = trust_buf - base_trust_buf
    # С небольшим запасом на округления
    assert gain_enabled >= gain_disabled - 1e-9, f"expected enabled gain >= disabled gain ({gain_enabled} vs {gain_disabled})"
    assert trust_buf <= 1.0 + 1e-9


def test_buffer_saturation_caps_at_one():
    """Проверяем что при trust≈0.99 прирост не выводит значение за предел 1.0."""
    os.environ['ONT_TRUST_VALENCE_BUFFER'] = '1'
    os.environ['ONT_TRUST_GAIN'] = '0.2'   # сделать сильнее для проверки насыщения
    os.environ['ONT_VALENCE_GAIN'] = '0.2'
    os.environ['ONT_TRUST_DECAY'] = '1.0'
    os.environ['ONT_VALENCE_DECAY'] = '1.0'
    _reload_config()
    sys_buf = _mk_system()
    # Устанавливаем оба слоя (fast/slow) для multilayer режима
    sys_buf.internal_state['trust'] = 0.99
    sys_buf.internal_state['trust_fast'] = 0.99
    sys_buf.internal_state['trust_slow'] = 0.99
    _apply_updates(sys_buf, PRAISE_TEXT, n=2)
    assert 0.95 <= sys_buf.internal_state['trust'] <= 1.0


def test_negative_event_decreases_trust_with_buffer():
    """Отрицательное событие (угроза) должно уменьшать trust при включённом буфере."""
    os.environ['ONT_TRUST_VALENCE_BUFFER'] = '1'
    os.environ['ONT_TRUST_GAIN'] = '0.04'
    os.environ['ONT_VALENCE_GAIN'] = '0.04'
    os.environ['ONT_TRUST_DECAY'] = '1.0'
    os.environ['ONT_VALENCE_DECAY'] = '1.0'
    _reload_config()
    sys_buf = _mk_system()
    start_trust = float(sys_buf.internal_state.get('trust', 0.5))
    _apply_updates(sys_buf, THREAT_TEXT, n=3)
    end_trust = float(sys_buf.internal_state.get('trust', 0.5))
    assert end_trust < start_trust, f"trust should decrease on threat sequence (start={start_trust}, end={end_trust})"


def test_no_internal_buffers_when_flag_disabled():
    """Если флаг выключен, атрибуты _trust_events/_valence_events не должны появляться."""
    os.environ['ONT_TRUST_VALENCE_BUFFER'] = '0'
    _reload_config()
    sys_no = _mk_system()
    _apply_updates(sys_no, PRAISE_TEXT, n=3)
    assert not hasattr(sys_no, '_trust_events')
    assert not hasattr(sys_no, '_valence_events')
