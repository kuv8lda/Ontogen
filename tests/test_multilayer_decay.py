import os
import importlib
import math


def _reload_config():
    import config  # noqa: F401
    return importlib.reload(config)


def _mk_system():
    from src.core.core import OntogenSystem
    return OntogenSystem()


def _neutral_step(sys, text: str = "Привет"):
    # observation=text, response=None, result=None
    sys._update_internal_state(text, None, None)  # type: ignore[attr-defined]


def test_multilayer_keys_present_when_enabled(monkeypatch):
    os.environ['ONT_MULTILAYER_DECAY_ENABLE'] = '1'
    _reload_config()
    sys = _mk_system()
    assert 'trust_fast' in sys.internal_state
    assert 'trust_slow' in sys.internal_state
    assert 'valence_fast' in sys.internal_state
    assert 'valence_slow' in sys.internal_state


def test_multilayer_absent_when_disabled(monkeypatch):
    os.environ['ONT_MULTILAYER_DECAY_ENABLE'] = '0'
    _reload_config()
    sys = _mk_system()
    assert 'trust_fast' not in sys.internal_state
    assert 'trust_slow' not in sys.internal_state


def test_trust_slow_exceeds_fast_under_praise_buffer(monkeypatch):
    # Enable multilayer + buffer so that praise events accumulate in slow layer
    os.environ['ONT_MULTILAYER_DECAY_ENABLE'] = '1'
    os.environ['ONT_TRUST_VALENCE_BUFFER'] = '1'
    # Make decay gentle so accumulation visible
    os.environ['ONT_TRUST_SLOW_DECAY'] = '0.995'
    os.environ['ONT_VALENCE_SLOW_DECAY'] = '0.995'
    # Gains moderate
    os.environ['ONT_TRUST_GAIN'] = '0.05'
    os.environ['ONT_VALENCE_GAIN'] = '0.05'
    # Disable event decay to isolate effect
    os.environ['ONT_TRUST_DECAY'] = '1.0'
    os.environ['ONT_VALENCE_DECAY'] = '1.0'
    _reload_config()
    sys = _mk_system()
    base_fast = float(sys.internal_state.get('trust_fast', 0.5))
    # Simulate praise intent via text (heuristic mapping in core)
    praise = "Ты молодец, спасибо тебе большое, я горжусь тобой"
    for _ in range(8):
        _neutral_step(sys, praise)
    fast = float(sys.internal_state['trust_fast'])
    slow = float(sys.internal_state['trust_slow'])
    # Expect slow >= fast and both >= baseline
    assert slow >= fast - 1e-6
    assert fast >= base_fast - 1e-6
    # Blended public trust between fast and slow
    public_trust = float(sys.internal_state['trust'])
    assert fast - 1e-6 <= public_trust <= slow + 1e-6


def test_curiosity_decay(monkeypatch):
    os.environ['ONT_MULTILAYER_DECAY_ENABLE'] = '1'
    # Strong decay to make effect deterministic
    os.environ['ONT_CURIOSITY_DECAY'] = '0.5'
    # Remove second novelty gain just in case
    os.environ['ONT_DISABLE_SECOND_NOVELTY_GAIN'] = '1'
    _reload_config()
    sys = _mk_system()
    # Freeze jitter by monkeypatching random.random to 0.5 (jitter=0)
    import random
    monkeypatch.setattr(random, 'random', lambda: 0.5)
    start = float(sys.internal_state.get('curiosity', 0.5))
    for _ in range(3):
        _neutral_step(sys, "Нейтральный текст")
    after = float(sys.internal_state.get('curiosity', 0.5))
    # With decay 0.5 and no positive drivers curiosity should drop noticeably
    assert after < start - 0.05, f"Curiosity should decay (start={start}, after={after})"
    assert 0.0 <= after <= 1.0


def test_public_trust_between_layers(monkeypatch):
    os.environ['ONT_MULTILAYER_DECAY_ENABLE'] = '1'
    os.environ['ONT_TRUST_VALENCE_BUFFER'] = '1'
    os.environ['ONT_TRUST_GAIN'] = '0.05'
    os.environ['ONT_TRUST_DECAY'] = '1.0'
    # Alpha extremes test: set alpha mid to ensure blend range
    os.environ['ONT_TRUST_FAST_ALPHA'] = '0.4'
    _reload_config()
    sys = _mk_system()
    # Artificially diverge layers
    sys.internal_state['trust_fast'] = 0.2
    sys.internal_state['trust_slow'] = 0.8
    # Force recompute by a neutral step (which triggers dynamics + blend)
    _neutral_step(sys, "Просто текст")
    public = float(sys.internal_state['trust'])
    fast = float(sys.internal_state['trust_fast'])
    slow = float(sys.internal_state['trust_slow'])
    assert fast <= public <= slow
    # Check that blend is approximately alpha*fast + (1-alpha)*slow
    alpha = 0.4
    expected = fast * alpha + slow * (1 - alpha)
    assert math.isclose(public, expected, rel_tol=1e-5, abs_tol=1e-5)
