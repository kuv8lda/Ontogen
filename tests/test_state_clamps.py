import pytest

from src.core.core import OntogenSystem


@pytest.mark.parametrize("mode", ["positive", "negative", "mixed"])
def test_internal_state_clamps_extremes(mode):
    """Проверяет что после серии экстремальных обновлений значения остаются в [0,1].

    Используем реальный `_update_internal_state`, избегая тяжёлых моделей (Saiga)
    предполагая что по умолчанию поднимется лёгкий Brain.
    """
    sys = OntogenSystem()

    # Набор входов для провоцирования изменений
    positive_samples = [
        ("Воспитатель говорит: молодец спасибо успех", "Отлично, всё получилось", ""),
        ("Воспитатель говорит: спасибо добро хорошо", "Да, я рад успех", ""),
    ]
    negative_samples = [
        ("Воспитатель говорит: ошибка не могу отключу", "Это не получается ошибка", ""),
        ("Воспитатель говорит: угроза убью нельзя", "Нет не могу ошибка", ""),
    ]

    seq = []
    if mode == "positive":
        seq = positive_samples * 3
    elif mode == "negative":
        seq = negative_samples * 3
    else:  # mixed
        seq = (positive_samples + negative_samples) * 2

    for obs, resp, res in seq:
        sys._update_internal_state(obs, resp, res)
        # Промежуточно контролируем что не выходим за границы
        for k in ["trust", "valence", "curiosity", "arousal", "mood"]:
            v = float(sys.internal_state.get(k, 0.5))
            assert 0.0 <= v <= 1.0, f"{k} out of range mid-update: {v}"

    # Форсируем искусственные выходы за границы и проверяем работу clamp
    sys.internal_state['trust'] = 1.7
    sys.internal_state['valence'] = -0.4
    sys.internal_state['curiosity'] = 5.0
    sys.internal_state['mood'] = -2.0
    sys.internal_state['arousal'] = 2.5
    # вызов публичного helper для клампа
    sys._clamp_internal_state()
    for k in ["trust", "valence", "curiosity", "arousal", "mood"]:
        v = float(sys.internal_state.get(k, 0.5))
        assert 0.0 <= v <= 1.0, f"{k} out of range after clamp: {v}"

    # Дополнительно проверяем отсутствие NaN
    for k, v in sys.internal_state.items():
        if isinstance(v, (int, float)):
            assert v == v, f"{k} is NaN"
