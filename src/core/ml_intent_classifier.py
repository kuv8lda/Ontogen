"""ML Intent Classifier Prototype (T-P4-043).

Каркас для ML-based intent classification с stub evaluation.
Требует обучающих данных для полной реализации.
"""
from __future__ import annotations
from typing import Dict, List, Optional, Tuple
import re


class ModelIntentClassifier:
    """ML-based intent classifier (stub implementation)."""
    
    INTENT_LABELS = ['praise', 'threat', 'request', 'punish', 'none']
    
    def __init__(self, model_path: Optional[str] = None):
        self.model_path = model_path
        self.model = None
        self.is_trained = False
        self.feature_vocab = {}
        self.label_map = {label: i for i, label in enumerate(self.INTENT_LABELS)}
        self.reverse_label_map = {i: label for label, i in self.label_map.items()}
    
    def _extract_features(self, text: str) -> Dict[str, float]:
        """Извлекает признаки из текста (bag-of-words baseline)."""
        text_lower = text.lower()
        tokens = re.findall(r'\w+', text_lower)
        
        features = {}
        # Unigrams
        for token in tokens:
            features[f'unigram_{token}'] = features.get(f'unigram_{token}', 0.0) + 1.0
        
        # Bigrams
        for i in range(len(tokens) - 1):
            bigram = f"{tokens[i]}_{tokens[i+1]}"
            features[f'bigram_{bigram}'] = features.get(f'bigram_{bigram}', 0.0) + 1.0
        
        # Length features
        features['length'] = float(len(tokens))
        features['has_question'] = 1.0 if '?' in text else 0.0
        features['has_exclamation'] = 1.0 if '!' in text else 0.0
        
        return features
    
    def train(self, training_data: List[Tuple[str, str]]):
        """Обучает классификатор на данных.
        
        Args:
            training_data: список (text, label)
        """
        if not training_data:
            return
        
        # Build vocabulary
        all_features = set()
        for text, _ in training_data:
            features = self._extract_features(text)
            all_features.update(features.keys())
        
        self.feature_vocab = {feat: i for i, feat in enumerate(sorted(all_features))}
        
        # Stub: в реальной реализации здесь будет обучение ML модели
        # (например, LogisticRegression или простая нейросеть)
        self.is_trained = True
    
    def predict(self, text: str) -> Dict[str, any]:
        """Предсказывает intent для текста.
        
        Returns:
            dict с полями:
                - intent: str
                - confidence: float [0,1]
                - probabilities: dict[str, float]
        """
        if not self.is_trained:
            # Fallback к rule-based
            return self._rule_based_fallback(text)
        
        features = self._extract_features(text)
        
        # Stub prediction (uniform distribution)
        probs = {label: 1.0 / len(self.INTENT_LABELS) for label in self.INTENT_LABELS}
        
        # В реальной реализации: model.predict_proba(features)
        intent = max(probs, key=probs.get)
        confidence = probs[intent]
        
        return {
            'intent': intent,
            'confidence': confidence,
            'probabilities': probs,
            'is_stub': True
        }
    
    def _rule_based_fallback(self, text: str) -> Dict:
        """Rule-based fallback когда модель не обучена."""
        text_lower = text.lower()
        
        # Simple keyword matching
        if any(kw in text_lower for kw in ['молодец', 'хорошо', 'спасибо']):
            return {'intent': 'praise', 'confidence': 0.7, 'probabilities': {}, 'is_fallback': True}
        elif any(kw in text_lower for kw in ['убью', 'накажу', 'отключу']):
            return {'intent': 'threat', 'confidence': 0.7, 'probabilities': {}, 'is_fallback': True}
        elif any(kw in text_lower for kw in ['пожалуйста', 'можешь', 'скажи']):
            return {'intent': 'request', 'confidence': 0.6, 'probabilities': {}, 'is_fallback': True}
        elif any(kw in text_lower for kw in ['наказан', 'штраф']):
            return {'intent': 'punish', 'confidence': 0.7, 'probabilities': {}, 'is_fallback': True}
        else:
            return {'intent': 'none', 'confidence': 0.5, 'probabilities': {}, 'is_fallback': True}
    
    def evaluate(self, test_data: List[Tuple[str, str]]) -> Dict[str, float]:
        """Оценивает качество классификатора.
        
        Args:
            test_data: список (text, true_label)
        
        Returns:
            dict с метриками: accuracy, precision, recall, f1
        """
        if not test_data:
            return {'accuracy': 0.0, 'precision': 0.0, 'recall': 0.0, 'f1': 0.0}
        
        correct = 0
        total = len(test_data)
        
        # Per-label stats
        label_stats = {label: {'tp': 0, 'fp': 0, 'fn': 0} 
                      for label in self.INTENT_LABELS}
        
        for text, true_label in test_data:
            pred = self.predict(text)
            pred_label = pred['intent']
            
            if pred_label == true_label:
                correct += 1
                label_stats[true_label]['tp'] += 1
            else:
                label_stats[pred_label]['fp'] += 1
                label_stats[true_label]['fn'] += 1
        
        accuracy = correct / total if total > 0 else 0.0
        
        # Macro-averaged precision/recall/f1
        precisions = []
        recalls = []
        f1s = []
        
        for label in self.INTENT_LABELS:
            tp = label_stats[label]['tp']
            fp = label_stats[label]['fp']
            fn = label_stats[label]['fn']
            
            prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
            rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
            f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0
            
            precisions.append(prec)
            recalls.append(rec)
            f1s.append(f1)
        
        return {
            'accuracy': accuracy,
            'precision': sum(precisions) / len(precisions) if precisions else 0.0,
            'recall': sum(recalls) / len(recalls) if recalls else 0.0,
            'f1': sum(f1s) / len(f1s) if f1s else 0.0
        }


__all__ = ['ModelIntentClassifier']
