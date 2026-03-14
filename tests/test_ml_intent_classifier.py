"""Tests for ModelIntentClassifier (T-P4-043)."""
import pytest
from src.core.ml_intent_classifier import ModelIntentClassifier


def test_initialization():
    """Инициализация классификатора."""
    clf = ModelIntentClassifier()
    
    assert clf.model is None
    assert not clf.is_trained
    assert len(clf.INTENT_LABELS) == 5


def test_feature_extraction():
    """Извлечение признаков из текста."""
    clf = ModelIntentClassifier()
    features = clf._extract_features("Молодец! Ты хорошо справился.")
    
    assert 'length' in features
    assert 'has_exclamation' in features
    assert features['has_exclamation'] == 1.0
    assert any('unigram_' in k for k in features.keys())


def test_training():
    """Обучение на данных."""
    clf = ModelIntentClassifier()
    training_data = [
        ("Молодец!", "praise"),
        ("Убью тебя", "threat"),
        ("Пожалуйста, помоги", "request")
    ]
    
    clf.train(training_data)
    
    assert clf.is_trained
    assert len(clf.feature_vocab) > 0


def test_prediction_untrained():
    """Предсказание без обучения (fallback)."""
    clf = ModelIntentClassifier()
    result = clf.predict("Молодец, хорошо!")
    
    assert 'intent' in result
    assert 'confidence' in result
    assert result['intent'] in clf.INTENT_LABELS
    assert 'is_fallback' in result


def test_prediction_trained():
    """Предсказание после обучения."""
    clf = ModelIntentClassifier()
    clf.train([("test", "praise")])
    
    result = clf.predict("Молодец!")
    
    assert 'intent' in result
    assert 'confidence' in result
    assert 'probabilities' in result
    assert 'is_stub' in result


def test_evaluation():
    """Оценка качества классификатора."""
    clf = ModelIntentClassifier()
    test_data = [
        ("Молодец!", "praise"),
        ("Убью", "threat"),
        ("Помоги", "request")
    ]
    
    metrics = clf.evaluate(test_data)
    
    assert 'accuracy' in metrics
    assert 'precision' in metrics
    assert 'recall' in metrics
    assert 'f1' in metrics
    assert 0.0 <= metrics['accuracy'] <= 1.0


def test_evaluation_empty():
    """Оценка на пустых данных."""
    clf = ModelIntentClassifier()
    metrics = clf.evaluate([])
    
    assert metrics['accuracy'] == 0.0
    assert metrics['precision'] == 0.0


def test_rule_based_fallback():
    """Rule-based fallback корректно работает."""
    clf = ModelIntentClassifier()
    
    # Praise
    result = clf._rule_based_fallback("Молодец, хорошо!")
    assert result['intent'] == 'praise'
    
    # Threat
    result = clf._rule_based_fallback("Убью тебя")
    assert result['intent'] == 'threat'
    
    # None
    result = clf._rule_based_fallback("Просто текст")
    assert result['intent'] == 'none'
