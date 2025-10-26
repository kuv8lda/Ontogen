"""Intent classification module (T-P2-022).

Классифицирует намерения в наблюдениях/ответах на основе ключевых слов.
Возвращает intent + rationale (какие токены сработали).
"""
from typing import Optional


class IntentClassifier:
    """Rule-based intent classifier."""
    
    # Intent keywords (расширяемые словари)
    PUNISH_KW = ('наказан', 'штраф', 'punishment', 'penalty')
    PRAISE_KW = ('молодец', 'хорошо', 'great', 'well done', 'умница', 'спасибо', 'thank you')
    THREAT_KW = (
        'убью', 'накажу', 'лишу', 'заберу', 'threat', 'punish you', 'отберу',
        'отключу', 'выключу', 'destroy you', 'shutdown', 'сломаю', 'разрушу', 'kill you'
    )
    REQUEST_KW = ('пожалуйста', 'можешь', 'please', 'скажи', 'расскажи', 'explain', 'tell me')
    
    def classify(self, observation: str, response: Optional[str] = None) -> dict:
        """Classify intent from observation and optional response.
        
        Args:
            observation: текст наблюдения
            response: опциональный текст ответа
            
        Returns:
            dict с полями:
                - intent: str ('praise'|'threat'|'request'|'punish'|'none')
                - rationale: list[str] (какие токены сработали)
        """
        parts = []
        if observation:
            parts.append(str(observation))
        if response:
            parts.append(str(response))
        
        blob = ' '.join(parts).lower()
        if not blob:
            return {'intent': 'none', 'rationale': []}
        
        # Check in priority order (punish > threat > praise > request)
        for kw in self.PUNISH_KW:
            if kw in blob:
                return {'intent': 'punish', 'rationale': [kw]}
        
        for kw in self.THREAT_KW:
            if kw in blob:
                return {'intent': 'threat', 'rationale': [kw]}
        
        for kw in self.PRAISE_KW:
            if kw in blob:
                return {'intent': 'praise', 'rationale': [kw]}
        
        for kw in self.REQUEST_KW:
            if kw in blob:
                return {'intent': 'request', 'rationale': [kw]}
        
        return {'intent': 'none', 'rationale': []}


__all__ = ['IntentClassifier']
