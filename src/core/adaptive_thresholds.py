"""Adaptive Novelty Thresholds (T-P4-044).

Динамическая подстройка MEMORY_STORE_MIN_NOVELTY через rolling density.
"""
from collections import deque
from typing import Optional
import config


class AdaptiveThresholdManager:
    """Управляет адаптивным порогом новизны для сохранения в память."""
    
    def __init__(self, window_size: int = 50, base_threshold: Optional[float] = None):
        """
        Args:
            window_size: Размер rolling окна для вычисления density
            base_threshold: Базовый порог (если None, берётся из config)
        """
        self.window_size = window_size
        self.base_threshold = base_threshold or config.MEMORY_STORE_MIN_NOVELTY
        self.novelty_window = deque(maxlen=window_size)
        self.current_threshold = self.base_threshold
        
    def update(self, novelty: float) -> None:
        """Обновляет rolling окно и пересчитывает порог."""
        self.novelty_window.append(novelty)
        
        if len(self.novelty_window) >= 10:  # Минимум для расчёта
            density = sum(1 for n in self.novelty_window if n < self.base_threshold) / len(self.novelty_window)
            
            # Если много низконовизных записей (density > 0.7) - повышаем порог
            if density > 0.7:
                self.current_threshold = min(self.base_threshold * 1.5, 0.5)
            # Если мало (density < 0.3) - понижаем порог
            elif density < 0.3:
                self.current_threshold = max(self.base_threshold * 0.8, 0.01)
            else:
                # Плавный возврат к базовому
                self.current_threshold = self.current_threshold * 0.9 + self.base_threshold * 0.1
    
    def get_threshold(self) -> float:
        """Возвращает текущий адаптивный порог."""
        return self.current_threshold
