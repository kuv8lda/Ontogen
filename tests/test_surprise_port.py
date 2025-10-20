import os
import importlib

def test_surprise_port_basic_normalization(monkeypatch):
    # Enable flag
    monkeypatch.setenv('ONT_SURPRISE_PORT_ENABLED', '1')
    from src.core.surprise_port import SurprisePort

    class DummyBrain:
        def __init__(self, vals):
            self._vals = vals
            self.last_surprise_source = 'dummy'
            self.last_surprise_reason = 'ok'
        def step(self):
            if self._vals:
                v = self._vals.pop(0)
                self.last_surprise = v
            else:
                self.last_surprise = None

    brain = DummyBrain([0.0, 10.0, 25.0, -5.0, 100.0])
    sp = SurprisePort(divisor=20.0, struct_logger=None)

    # step through values and assert normalization/clamp
    expected = [0.0, 0.5, 1.0, 0.0, 1.0]
    outs = []
    for e in expected:
        brain.step()
        out = sp.acquire(brain)
        outs.append(out['surprise_norm'])
    assert outs == expected
    snap = sp.get_last()
    assert snap.prediction_error == 1.0
    # reset
    sp.reset()
    snap2 = sp.get_last()
    assert snap2.surprise_raw is None and snap2.prediction_error is None


def test_surprise_port_integration_flag(monkeypatch):
    monkeypatch.setenv('ONT_SURPRISE_PORT_ENABLED', '1')
    # Re-import core to ensure flag read
    import src.core.feature_flags as ff
    ff.invalidate()
    from src.core.core import OntogenSystem
    sys = OntogenSystem()
    # Provide brain last_surprise
    sys.brain.last_surprise = 15.0
    # call update to trigger acquisition & emission path (simplified)
    sys._update_internal_state('наблюдение', 'ответ', {})
    # If port enabled, internal legacy _last_surprise mirrors raw 15.0
    assert sys._last_surprise == 15.0
    # Unified metrics emitter may exist depending on env; prediction_error path used via port (norm 0.75)
    if getattr(sys, '_surprise_port', None) is not None:
        pe = sys._surprise_port.get_last().prediction_error
        assert 0.0 <= pe <= 1.0
