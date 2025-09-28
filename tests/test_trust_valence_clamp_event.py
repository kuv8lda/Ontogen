from src.core.core import OntogenSystem

class _CaptureHandler:
    def __init__(self):
        self.events = []
    def info(self, event, **kwargs):
        if event in ('trust.clamp', 'valence.clamp'):
            self.events.append({'event': event, **kwargs})
    def log_metric_row(self, row):
        pass
    def warning(self, *a, **k):
        pass
    def error(self, *a, **k):
        pass

def test_trust_valence_final_clamp_events(monkeypatch):
    sys = OntogenSystem()
    cap = _CaptureHandler()
    monkeypatch.setattr(sys, '_struct_logger', cap, raising=False)

    # Первый апдейт для инициализации состояний
    sys._update_internal_state("наблюдение", "ответ", {})

    # Искусственно выведем trust и valence за границы
    sys.internal_state['trust'] = 1.9
    sys.internal_state['valence'] = -0.7

    # Второй апдейт должен вызвать пост-guard clamp
    sys._update_internal_state("наблюдение2", "ответ2", {})

    assert 0.0 <= sys.internal_state['trust'] <= 1.0
    assert 0.0 <= sys.internal_state['valence'] <= 1.0

    trust_events = [e for e in cap.events if e['event'] == 'trust.clamp']
    val_events = [e for e in cap.events if e['event'] == 'valence.clamp']

    assert trust_events, 'trust.clamp event not emitted'
    assert val_events, 'valence.clamp event not emitted'

    # Проверяем наличие before/after
    for ev in trust_events + val_events:
        assert 'before' in ev and 'after' in ev
        assert 0.0 <= ev['after'] <= 1.0
