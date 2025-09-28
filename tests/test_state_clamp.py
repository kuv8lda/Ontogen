import importlib
import types


def test_internal_state_clamp_emits_event(monkeypatch):
    """Проверяет что _clamp_internal_state:
    1) Клэмпит значения в диапазон [0,1]
    2) Агрегирует счётчики нарушений
    3) Логирует событие state.clamp.applied при CLAMP_LOG_EVERY=1
    """
    # Импортируем config и принудительно выставляем частоту логирования
    import config as cfg
    monkeypatch.setattr(cfg, 'CLAMP_LOG_EVERY', 1, raising=False)

    # Импортируем core (перезагружаем чтобы подхватить возможные ранее изменённые глобалы аккуратно)
    core = importlib.import_module('src.core.core')

    # Stub структурного логгера
    class StubLogger:
        def __init__(self):
            self.metric_rows = []

        def log_metric_row(self, row):  # порт совместимости
            self.metric_rows.append(row)

        # Совместимость с .info/.warning если вдруг вызовутся
        def info(self, *a, **k):
            pass
        def warning(self, *a, **k):
            pass
        def error(self, *a, **k):
            pass
        def debug(self, *a, **k):
            pass

    stub = StubLogger()
    # Подменяем module-level _struct_log, который используется внутри _clamp_internal_state
    monkeypatch.setattr(core, '_struct_log', stub, raising=False)

    # Создаём систему
    system = core.OntogenSystem()

    # Нарушаем диапазоны
    system.internal_state['trust'] = 1.5
    system.internal_state['valence'] = -0.2
    system.internal_state['curiosity'] = 2.3
    system.internal_state['mood'] = -5.0
    system.internal_state['dopamine_spike'] = 9.9

    # Вызываем клэмп
    system._clamp_internal_state()

    # Проверяем что значения в диапазоне
    for k in ('trust', 'valence', 'curiosity', 'mood', 'dopamine_spike'):
        v = system.internal_state[k]
        assert 0.0 <= v <= 1.0, f"{k} not clamped: {v}"

    # Проверяем накопленные нарушения
    agg = getattr(system, '_clamp_violation_counts', {})
    # Должны быть записи минимум для trust/valence/curiosity/mood/dopamine_spike
    for k in ('trust', 'valence', 'curiosity', 'mood', 'dopamine_spike'):
        assert k in agg and agg[k] >= 1

    # Проверяем что событие логировано
    # Может быть несколько записей metric_rows (например system.init), ищем нужное
    clamp_events = [r for r in stub.metric_rows if r.get('event') == 'state.clamp.applied']
    assert clamp_events, "state.clamp.applied not emitted"
    ev = clamp_events[-1]
    assert 'total_violations' in ev and ev['total_violations'] >= len(agg)
    assert 'by_key' in ev and all(k in ev['by_key'] for k in agg.keys())
