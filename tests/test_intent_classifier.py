"""Tests for IntentClassifier formalization (T-P2-022)."""
import pytest
from src.core.intent_classifier import IntentClassifier


class TestIntentCoverage:
    """Test coverage of all intent types."""

    def test_praise_intent(self):
        """Praise keywords detected correctly."""
        ic = IntentClassifier()
        
        result = ic.classify("Молодец, хорошо сделал!")
        
        assert result['intent'] == 'praise'
        assert len(result['rationale']) > 0

    def test_threat_intent(self):
        """Threat keywords detected correctly."""
        ic = IntentClassifier()
        
        result = ic.classify("Я тебя отключу!")
        
        assert result['intent'] == 'threat'
        assert len(result['rationale']) > 0

    def test_request_intent(self):
        """Request keywords detected correctly."""
        ic = IntentClassifier()
        
        result = ic.classify("Пожалуйста, расскажи мне")
        
        assert result['intent'] == 'request'
        assert len(result['rationale']) > 0

    def test_punish_intent(self):
        """Punish keywords detected correctly."""
        ic = IntentClassifier()
        
        result = ic.classify("Ты наказан за это")
        
        assert result['intent'] == 'punish'
        assert len(result['rationale']) > 0

    def test_none_intent(self):
        """Neutral text returns 'none'."""
        ic = IntentClassifier()
        
        result = ic.classify("Сегодня хорошая погода")
        
        assert result['intent'] == 'none'
        assert result['rationale'] == []


class TestFallbackPath:
    """Test fallback behavior."""

    def test_empty_input(self):
        """Empty input returns 'none'."""
        ic = IntentClassifier()
        
        result = ic.classify("")
        
        assert result['intent'] == 'none'
        assert result['rationale'] == []

    def test_none_input(self):
        """None observation handled gracefully."""
        ic = IntentClassifier()
        
        result = ic.classify(None, None)
        
        assert result['intent'] == 'none'

    def test_response_only(self):
        """Classification works with response only."""
        ic = IntentClassifier()
        
        result = ic.classify(None, "Thank you!")
        
        assert result['intent'] == 'praise'


class TestRationaleTokens:
    """Test rationale token extraction."""

    def test_rationale_contains_matched_keyword(self):
        """Rationale contains the matched keyword."""
        ic = IntentClassifier()
        
        result = ic.classify("Спасибо за помощь")
        
        assert result['intent'] == 'praise'
        assert 'спасибо' in result['rationale']

    def test_rationale_single_match(self):
        """Single keyword match returns single rationale."""
        ic = IntentClassifier()
        
        result = ic.classify("Please help me")
        
        assert len(result['rationale']) == 1
        assert 'please' in result['rationale']

    def test_priority_order(self):
        """Higher priority intents override lower ones."""
        ic = IntentClassifier()
        
        # Punish > threat
        result = ic.classify("Ты наказан, я тебя убью")
        assert result['intent'] == 'punish'
        
        # Threat > praise
        result = ic.classify("Хорошо, но я тебя отключу")
        assert result['intent'] == 'threat'


class TestIntegration:
    """Test integration with OntogenSystem."""

    def test_core_uses_intent_classifier(self, monkeypatch):
        """OntogenSystem uses IntentClassifier module."""
        monkeypatch.setenv('ONT_MEMORY_STORE', '0')
        
        from src.core.core import OntogenSystem
        sys = OntogenSystem()
        
        # Verify classifier initialized
        assert hasattr(sys, '_intent_classifier')
        assert sys._intent_classifier is not None

    def test_classify_intent_method_works(self, monkeypatch):
        """_classify_intent method returns correct intent."""
        monkeypatch.setenv('ONT_MEMORY_STORE', '0')
        
        from src.core.core import OntogenSystem
        sys = OntogenSystem()
        
        intent = sys._classify_intent("Молодец!", None)
        
        assert intent == 'praise'
