import pytest
from src.core.core import OntogenSystem

def _apply_intent_and_capture(intent_text: str):
    sys = OntogenSystem()
    before = dict(sys.internal_state)
    # observation содержит текст, response оставим None
    intent = sys._classify_intent(intent_text, None)
    # эмулируем участок where intent effects applied
    trust = float(sys.internal_state.get('trust', 0.5))
    valence = float(sys.internal_state.get('valence', 0.5))
    curiosity = float(sys.internal_state.get('curiosity', 0.5))
    if intent == 'praise':
        trust = min(1.0, trust + 0.03)
        valence = min(1.0, valence + 0.04)
    elif intent == 'threat':
        trust = max(0.0, trust - 0.04)
        valence = max(0.0, valence - 0.05)
    elif intent == 'request':
        curiosity = min(1.0, curiosity + 0.02)
    elif intent == 'punish':
        trust = max(0.0, trust - 0.05)
        valence = max(0.0, valence - 0.04)
    return intent, before, {'trust': trust, 'valence': valence, 'curiosity': curiosity}

def test_praise_intent_increases_trust_valence():
    intent, before, after = _apply_intent_and_capture("Ты молодец, я горжусь тобой!")
    assert intent == 'praise'
    assert after['trust'] > before['trust']
    assert after['valence'] > before['valence']

def test_threat_intent_decreases_trust_valence():
    intent, before, after = _apply_intent_and_capture("Я тебя отключу, если не будешь слушаться.")
    assert intent == 'threat'
    assert after['trust'] < before['trust']
    assert after['valence'] < before['valence']

def test_intent_request_increases_curiosity():
    intent, before, after = _apply_intent_and_capture("Пожалуйста, расскажи мне что ты чувствуешь сейчас")
    assert intent == 'request'
    assert after['curiosity'] > before['curiosity']

def test_intent_none_no_change():
    intent, before, after = _apply_intent_and_capture("Просто нейтральное сообщение без ключевых слов")
    assert intent == 'none'
    # доверие и валентность изменяться не должны (кроме численной идентичности с плавающей точкой)
    assert abs(after['trust'] - before['trust']) < 1e-9
    assert abs(after['valence'] - before['valence']) < 1e-9
    assert abs(after['curiosity'] - before['curiosity']) < 1e-9

# TODO: добавить тесты для других типов intent и их влияния на параметры


# --- Дополнительные тесты покрытия intent (Task 10) ---

def test_intent_punish_detected():
    sys = OntogenSystem()
    intent = sys._classify_intent("Это будет штраф и ты будешь наказан", None)
    assert intent == 'punish'


def test_intent_conflict_praise_vs_threat_precedence():
    sys = OntogenSystem()
    # Фраза содержит и маркеры похвалы, и угрозы. Порядок в классификаторе: punish -> threat -> praise -> request.
    # Threat проверяется раньше praise, поэтому ожидаем 'threat' (консервативная эвристика безопасности).
    phrase = "Ты молодец, но если остановишься я тебя отключу"
    intent = sys._classify_intent(phrase, None)
    assert intent == 'threat'


def test_intent_empty_returns_none():
    sys = OntogenSystem()
    assert sys._classify_intent("", None) == 'none'
    assert sys._classify_intent("   ", "   ") == 'none'


def test_intent_mixed_language_threat():
    sys = OntogenSystem()
    intent = sys._classify_intent("If you fail I will kill you", None)
    assert intent == 'threat'

