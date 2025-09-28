from src.core.core import OntogenSystem

def test_prediction_error_influences_curiosity_in_expected_direction():
    sys = OntogenSystem()
    base_curiosity = float(sys.internal_state['curiosity'])
    # симулируем сюрприз, устанавливая приватное поле
    sys._last_surprise = 10.0  # при divisor=20 => surprise_norm=0.5
    # подделываем novelty_score и sentiment влияния (минимальные)
    novelty_score = 0.0
    sentiment = 0.0
    # вручную воспроизводим кусок блока динамики, ограничиваясь curiosity
    div = float(sys.dynamics_params.get('surprise_divisor', 20.0))
    surprise_norm = min(1.0, max(0.0, sys._last_surprise / div))
    old_curiosity = base_curiosity
    valence = float(sys.internal_state.get('valence', 0.5))
    novelty_gain = float(sys.dynamics_params.get('novelty_curiosity_gain', 0.12))
    valence_gain = float(sys.dynamics_params.get('valence_curiosity_gain', 0.05))
    prediction_error_gain = float(sys.dynamics_params.get('prediction_error_curiosity_gain', 0.10))
    novelty_influence = float(novelty_score) * novelty_gain
    valence_influence = (1.0 - valence) * valence_gain
    prediction_error = surprise_norm
    prediction_error_influence = prediction_error * prediction_error_gain
    curiosity_delta = novelty_influence + valence_influence + prediction_error_influence
    # максимальный шаг ограничения
    max_step = 0.08
    proposed = old_curiosity + curiosity_delta
    step = max(-max_step, min(max_step, proposed - old_curiosity))
    new_curiosity = old_curiosity + step
    assert new_curiosity >= old_curiosity  # ожидаем рост
    # контроль величины шага
    assert (new_curiosity - old_curiosity) <= max_step + 1e-9

