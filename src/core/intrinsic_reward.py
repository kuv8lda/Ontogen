"""Внутренняя мотивация (intrinsic motivation) — НЕ дрессировка!

Моделирует естественное любопытство живого существа:
 - Новизна → интерес к неизвестному
 - Surprise → реакция на неожиданное
 - Learning progress → удовлетворение от понимания

Это ВНУТРЕННЯЯ динамика, а не внешнее подкрепление.
Аналогия: младенец тянется к новой игрушке не за награду, а потому что интересно.

Функция update_intrinsic принимает:
    novelty: float [0..1] — насколько ситуация нова
    prediction_error: Optional[float] [0..1] — насколько мир непредсказуем

Возвращает:
    'reward' — внутренний "интерес" (влияет на curiosity/valence)
    компоненты: novelty, surprise, pred_err (learning progress)
"""
from __future__ import annotations
from collections import deque
from typing import Optional, Deque, Dict
import math


class IntrinsicRewardModule:
    def __init__(self,
                 window: int = 30,
                 ema_alpha: float = 0.2,
                 learn_threshold: float = 0.005,
                 w_novelty: float = 0.4,
                 w_surprise: float = 0.3,
                 w_pred_err: float = 0.3):
        self.window = max(5, window)
        self.buffer: Deque[float] = deque(maxlen=self.window)
        self.ema_alpha = ema_alpha
        self.learn_threshold = learn_threshold
        # Auto-normalize weights (T-P2-026)
        total = w_novelty + w_surprise + w_pred_err
        if total > 0:
            self.w_novelty = w_novelty / total
            self.w_surprise = w_surprise / total
            self.w_pred_err = w_pred_err / total
        else:
            self.w_novelty = 1.0 / 3
            self.w_surprise = 1.0 / 3
            self.w_pred_err = 1.0 / 3
        self.ema_error: Optional[float] = None
        self.ema_prev: Optional[float] = None
        self.reward_trace: float = 0.0
        self.trace_alpha: float = 0.1

    @staticmethod
    def _sigmoid(x: float, k: float = 6.0, x0: float = 0.5) -> float:
        z = k * (x - x0)
        if z >= 0:
            return 1.0 / (1.0 + math.exp(-z))
        else:
            ez = math.exp(z)
            return ez / (1.0 + ez)

    def update_intrinsic(self, novelty: float, prediction_error: Optional[float]) -> Dict[str, float]:
        novelty_clamped = max(0.0, min(1.0, float(novelty)))
        pe_val = 0.0
        if prediction_error is not None:
            pe = max(0.0, min(1.0, float(prediction_error)))
            pe_val = pe
            self.buffer.append(pe)
            # EMA
            if self.ema_error is None:
                self.ema_error = pe
            else:
                self.ema_error = self.ema_alpha * pe + (1 - self.ema_alpha) * self.ema_error

        ema_prev = self.ema_prev if self.ema_prev is not None else (self.ema_error or 0.0)
        ema_curr = self.ema_error if self.ema_error is not None else 0.0
        # learning gain: снижение EMA ошибки (pred_err component)
        raw_gain = max(0.0, ema_prev - ema_curr - self.learn_threshold)
        pred_err_component = raw_gain

        novelty_bonus = (self._sigmoid(novelty_clamped, k=6.0, x0=0.4) - 0.5) * 2.0
        if novelty_bonus < 0:
            novelty_bonus *= 0.3
        novelty_component = max(0.0, novelty_bonus)
        
        # Surprise component (raw value)
        surprise_component = pe_val

        # Weighted sum (T-P2-026)
        reward = (self.w_novelty * novelty_component +
                  self.w_surprise * surprise_component +
                  self.w_pred_err * pred_err_component)
        reward = max(0.0, reward)

        self.reward_trace = self.trace_alpha * reward + (1 - self.trace_alpha) * self.reward_trace
        self.ema_prev = ema_curr

        return {
            'reward': reward,
            'novelty_component': novelty_component,
            'surprise_component': surprise_component,
            'pred_err_component': pred_err_component,
            'ema_error': ema_curr,
            'ema_prev': ema_prev,
            'reward_trace': self.reward_trace,
        }

__all__ = ["IntrinsicRewardModule"]
