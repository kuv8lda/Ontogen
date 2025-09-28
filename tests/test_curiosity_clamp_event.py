import io
import json

from src.core.core import OntogenSystem
from src.core.logging_bootstrap import get_logger

class _CaptureHandler:
    def __init__(self):
        self.events = []
    def info(self, event, **kwargs):
        # сохраняем только наше событие
        if event == 'curiosity.clamp':
            rec = {'event': event, **kwargs}
            self.events.append(rec)
    # совместимость если где-то вызываются другие методы
    def log_metric_row(self, row):
        pass
    def warning(self, *a, **k):
        pass
    def error(self, *a, **k):
        pass


def test_curiosity_final_clamp_event_emitted_when_out_of_range(monkeypatch):
    sys = OntogenSystem()
    cap = _CaptureHandler()
    # Подменяем структурный логгер внутри системы (если присутствует attr)
    monkeypatch.setattr(sys, '_struct_logger', cap, raising=False)

    # Имитируем update, но сначала выставим curiosity вне диапазона после стандартных шагов.
    # Шаг 1: произвести обычный апдейт чтобы инициализировать контексты
    sys._update_internal_state("наблюдение базовое", "ответ", {})

    # Шаг 2: вручную сильно превышаем curiosity и запускаем ещё один апдейт без сильных драйверов
    sys.internal_state['curiosity'] = 3.7  # намеренно выше 1
    # Второй апдейт должен вызвать пост-guard clamp и сгенерировать событие curiosity.clamp
    sys._update_internal_state("ещё одно наблюдение", "ответ", {})

    assert 0.0 <= sys.internal_state['curiosity'] <= 1.0, "Curiosity not clamped into [0,1]"
    # Проверяем что событие зафиксировано (допускаем >=1, если несколько путей)
    assert any(e.get('event') == 'curiosity.clamp' for e in cap.events), "curiosity.clamp event not emitted"

    # sanity: событие содержит before/after
    evt = next(e for e in cap.events if e['event'] == 'curiosity.clamp')
    assert 'before' in evt and 'after' in evt, "Event missing before/after"
    assert evt['after'] <= 1.0 and evt['after'] >= 0.0
