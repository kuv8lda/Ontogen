"""Intrinsic Reward V2 — многофакторная функция с обучаемыми весами (T-P4-042).

Расширяет базовый IntrinsicRewardModule:
- Динамическая подстройка весов через gradient-free optimization
- Дополнительные факторы: semantic_depth, exploration_bonus
- Адаптивная нормализация компонентов
"""
from __future__ import annotations
from typing import Dict, Optional
import math


class IntrinsicRewardV2:
    def __init__(self,
                 w_novelty: float = 0.3,
                 w_surprise: float = 0.25,
                 w_pred_err: float = 0.2,
                 w_semantic: float = 0.15,
                 w_exploration: float = 0.1,
                 learning_rate: float = 0.01):
        # Веса (нормализуются автоматически)
        self.weights = {
            'novelty': w_novelty,
            'surprise': w_surprise,
            'pred_err': w_pred_err,
            'semantic': w_semantic,
            'exploration': w_exploration
        }
        self._normalize_weights()
        
        # Адаптивные параметры
        self.learning_rate = learning_rate
        self.reward_history = []
        self.max_history = 100
        
        # Статистика компонентов для нормализации
        self.component_stats = {k: {'mean': 0.0, 'std': 1.0, 'count': 0} 
                               for k in self.weights.keys()}
    
    def _normalize_weights(self):
        total = sum(self.weights.values())
        if total > 0:
            for k in self.weights:
                self.weights[k] /= total
    
    def _update_component_stats(self, component: str, value: float):
        """Обновляет running statistics для компонента."""
        stats = self.component_stats[component]
        n = stats['count']
        
        # Online mean/std update (Welford's algorithm)
        delta = value - stats['mean']
        stats['mean'] += delta / (n + 1)
        delta2 = value - stats['mean']
        if n > 0:
            stats['std'] = math.sqrt((n * stats['std']**2 + delta * delta2) / (n + 1))
        stats['count'] = n + 1
    
    def _normalize_component(self, component: str, value: float) -> float:
        """Z-score нормализация компонента."""
        stats = self.component_stats[component]
        if stats['count'] < 2 or stats['std'] < 1e-6:
            return value
        return (value - stats['mean']) / stats['std']
    
    def compute(self,
                novelty: float,
                surprise: Optional[float] = None,
                prediction_error: Optional[float] = None,
                semantic_depth: Optional[float] = None,
                exploration_bonus: Optional[float] = None) -> Dict[str, float]:
        """Вычисляет intrinsic reward с адаптивными весами.
        
        Args:
            novelty: новизна [0,1]
            surprise: сюрприз [0,1]
            prediction_error: ошибка предсказания [0,1]
            semantic_depth: семантическая глубина [0,1]
            exploration_bonus: бонус за исследование [0,1]
        
        Returns:
            dict с reward и компонентами
        """
        # Clamp inputs
        novelty = max(0.0, min(1.0, float(novelty)))
        surprise_val = max(0.0, min(1.0, float(surprise or 0.0)))
        pred_err_val = max(0.0, min(1.0, float(prediction_error or 0.0)))
        semantic_val = max(0.0, min(1.0, float(semantic_depth or 0.0)))
        exploration_val = max(0.0, min(1.0, float(exploration_bonus or 0.0)))
        
        # Compute raw components
        components_raw = {
            'novelty': novelty,
            'surprise': surprise_val,
            'pred_err': pred_err_val,
            'semantic': semantic_val,
            'exploration': exploration_val
        }
        
        # Update stats and normalize
        components_norm = {}
        for k, v in components_raw.items():
            self._update_component_stats(k, v)
            components_norm[k] = self._normalize_component(k, v)
        
        # Weighted sum
        reward = sum(self.weights[k] * components_norm[k] 
                    for k in self.weights.keys())
        reward = max(0.0, reward)
        
        # Store history
        self.reward_history.append(reward)
        if len(self.reward_history) > self.max_history:
            self.reward_history.pop(0)
        
        return {
            'reward': reward,
            'components_raw': components_raw,
            'components_norm': components_norm,
            'weights': dict(self.weights)
        }
    
    def adapt_weights(self, feedback: float):
        """Адаптирует веса на основе обратной связи.
        
        Args:
            feedback: сигнал обратной связи [-1, 1]
                     (например, изменение curiosity или valence)
        """
        if not self.reward_history:
            return
        
        # Gradient-free: увеличиваем веса компонентов при положительной обратной связи
        recent_reward = self.reward_history[-1]
        if abs(feedback) < 0.01:
            return
        
        # Простая эвристика: усиливаем веса при положительной обратной связи
        for k in self.weights:
            delta = self.learning_rate * feedback * recent_reward
            self.weights[k] = max(0.01, self.weights[k] + delta)
        
        self._normalize_weights()
    
    def get_stats(self) -> Dict:
        """Возвращает статистику для мониторинга."""
        return {
            'weights': dict(self.weights),
            'reward_mean': sum(self.reward_history) / len(self.reward_history) if self.reward_history else 0.0,
            'reward_history_size': len(self.reward_history),
            'component_stats': {k: {'mean': v['mean'], 'std': v['std'], 'count': v['count']}
                               for k, v in self.component_stats.items()}
        }


__all__ = ['IntrinsicRewardV2']
