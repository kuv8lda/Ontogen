"""Enhanced Semantic Health (T-P4-045 + Iteration G).

Предиктивная диагностика и автовосстановление semantic health.
"""
import config
import logging
from typing import List, Dict, Optional
import numpy as np

logger = logging.getLogger(__name__)


class SemanticHealthMonitor:
    """Мониторит здоровье semantic пути с предиктивными метриками."""
    
    def __init__(self, base_alpha: float = None):
        """
        Args:
            base_alpha: Базовое значение alpha (если None, берётся из config)
        """
        self.base_alpha = base_alpha if base_alpha is not None else config.SEMANTIC_NOVELTY_ALPHA
        self.current_alpha = self.base_alpha
        self.fail_count = 0
        self.success_count = 0
        self.health_history: List[float] = []
        self.recovery_attempts = 0
        
    def report_failure(self) -> None:
        """Регистрирует сбой semantic пути."""
        self.fail_count += 1
        self.success_count = 0
        self.health_history.append(0.0)
        
        if self.fail_count >= 3:
            self.current_alpha = max(0.0, self.base_alpha * 0.5)
            logger.warning("semantic_health.degraded", extra={
                "fail_count": self.fail_count,
                "alpha": self.current_alpha
            })
    
    def report_success(self) -> None:
        """Регистрирует успешное использование semantic пути."""
        self.success_count += 1
        self.fail_count = 0
        self.health_history.append(1.0)
        
        if self.success_count >= 5:
            self.current_alpha = self.current_alpha * 0.8 + self.base_alpha * 0.2
    
    def get_alpha(self) -> float:
        """Возвращает текущее значение alpha."""
        return self.current_alpha
    
    def get_health_score(self) -> float:
        """Вычисляет текущий health score [0, 1].
        
        Returns:
            Health score (1.0 = healthy, 0.0 = degraded)
        """
        if not self.health_history:
            return 1.0
        
        recent = self.health_history[-20:]
        weights = np.exp(np.linspace(-1, 0, len(recent)))
        weights /= weights.sum()
        
        return float(np.average(recent, weights=weights))
    
    def predict_degradation_risk(self) -> float:
        """Предсказывает риск деградации [0, 1].
        
        Returns:
            Risk score (0.0 = low risk, 1.0 = high risk)
        """
        if len(self.health_history) < 5:
            return 0.0
        
        recent = self.health_history[-10:]
        x = np.arange(len(recent))
        slope = np.polyfit(x, recent, 1)[0]
        
        risk = max(0.0, -slope * 5.0)
        return min(1.0, risk)
    
    def auto_recover(self) -> bool:
        """Попытка автовосстановления.
        
        Returns:
            True if recovery initiated
        """
        health = self.get_health_score()
        risk = self.predict_degradation_risk()
        
        if health < 0.3 or risk > 0.7:
            self.recovery_attempts += 1
            self.current_alpha = self.base_alpha * 0.3
            self.fail_count = 0
            
            logger.info("semantic_health.auto_recovery", extra={
                "health": health,
                "risk": risk,
                "attempt": self.recovery_attempts
            })
            return True
        
        return False
    
    def get_diagnostics(self) -> Dict:
        """Получить полную диагностику.
        
        Returns:
            Dict with health metrics
        """
        return {
            "health_score": self.get_health_score(),
            "degradation_risk": self.predict_degradation_risk(),
            "current_alpha": self.current_alpha,
            "fail_count": self.fail_count,
            "success_count": self.success_count,
            "recovery_attempts": self.recovery_attempts
        }


class SemanticHealthPredictor:
    """Предиктивная модель для semantic health."""
    
    def __init__(self, window_size: int = 20):
        self.window_size = window_size
        self.history: List[Dict] = []
    
    def add_observation(self, health_score: float, context: Optional[Dict] = None) -> None:
        """Добавить наблюдение.
        
        Args:
            health_score: Current health [0, 1]
            context: Optional context (arousal, trust, etc.)
        """
        obs = {"health": health_score, "context": context or {}}
        self.history.append(obs)
        
        if len(self.history) > self.window_size:
            self.history = self.history[-self.window_size:]
    
    def predict_next_health(self) -> float:
        """Предсказать следующий health score.
        
        Returns:
            Predicted health [0, 1]
        """
        if len(self.history) < 3:
            return 1.0
        
        recent = [obs["health"] for obs in self.history[-5:]]
        x = np.arange(len(recent))
        coeffs = np.polyfit(x, recent, 1)
        
        next_x = len(recent)
        predicted = coeffs[0] * next_x + coeffs[1]
        
        return np.clip(predicted, 0.0, 1.0)
    
    def recommend_action(self) -> str:
        """Рекомендовать действие на основе предсказания.
        
        Returns:
            Action recommendation
        """
        predicted = self.predict_next_health()
        current = self.history[-1]["health"] if self.history else 1.0
        
        if predicted < 0.3:
            return "emergency_recovery"
        elif predicted < 0.5 and predicted < current:
            return "preventive_recovery"
        elif predicted > 0.8:
            return "increase_alpha"
        else:
            return "maintain"
