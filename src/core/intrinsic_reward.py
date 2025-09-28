"""Базовая логика intrinsic reward (этап 1).

Компоненты:
 - Буфер последних prediction_error (0..1)
 - EMA ошибки (learning progress = положительное снижение)
 - novelty бонус (плавная сигмоидная функция от novelty)
 - Расчёт intrinsic_reward и хранение скользящего среднего

Функция update_intrinsic принимает:
    novelty: float [0..1]
    prediction_error: Optional[float] [0..1]

Возвращает словарь с:
    reward, learning_gain, novelty_bonus, ema_error, ema_prev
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
                 w_learn: float = 1.0,
                 w_novelty: float = 0.4):
        self.window = max(5, window)
        self.buffer: Deque[float] = deque(maxlen=self.window)
        self.ema_alpha = ema_alpha
        self.learn_threshold = learn_threshold
        self.w_learn = w_learn
        self.w_novelty = w_novelty
        self.ema_error: Optional[float] = None
        self.ema_prev: Optional[float] = None
        self.reward_trace: float = 0.0  # скользящее среднее награды для будущих стадий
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
        if prediction_error is not None:
            pe = max(0.0, min(1.0, float(prediction_error)))
            self.buffer.append(pe)
            # EMA
            if self.ema_error is None:
                self.ema_error = pe
            else:
                self.ema_error = self.ema_alpha * pe + (1 - self.ema_alpha) * self.ema_error
        else:
            pe = float('nan')

        ema_prev = self.ema_prev if self.ema_prev is not None else (self.ema_error or 0.0)
        ema_curr = self.ema_error if self.ema_error is not None else 0.0
        # learning gain: снижение EMA ошибки
        raw_gain = max(0.0, ema_prev - ema_curr - self.learn_threshold)
        learning_gain = raw_gain

        novelty_bonus = (self._sigmoid(novelty_clamped, k=6.0, x0=0.4) - 0.5) * 2.0  # -> примерно [-1,1]
        if novelty_bonus < 0:
            novelty_bonus *= 0.3  # штрафы за низкую новизну мягкие

        reward = self.w_learn * learning_gain + self.w_novelty * max(0.0, novelty_bonus)
        reward = max(0.0, reward)  # отрицательных базово нет на первой стадии

        # обновим след награды
        self.reward_trace = self.trace_alpha * reward + (1 - self.trace_alpha) * self.reward_trace

        # сохранить ema_prev для следующего шага
        self.ema_prev = ema_curr

        return {
            'reward': reward,
            'learning_gain': learning_gain,
            'novelty_bonus': novelty_bonus,
            'ema_error': ema_curr,
            'ema_prev': ema_prev,
            'reward_trace': self.reward_trace,
        }

__all__ = ["IntrinsicRewardModule"]
