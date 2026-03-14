"""Memory decay system - natural forgetting of unused memories.

T-NATURAL-003: Естественное забывание неиспользуемых воспоминаний.

Философия:
- Человеческий мозг забывает неиспользуемую информацию
- Кривая забывания Эббингауза: экспоненциальный decay
- Частота доступа повышает retention
- Важные воспоминания консолидируются
"""
import time
import math


class MemoryDecayTracker:
    """Отслеживание decay воспоминаний."""
    
    def __init__(self, half_life_days: float = 7.0):
        """
        Args:
            half_life_days: Период полураспада в днях (default 7)
        """
        self.half_life_seconds = half_life_days * 86400
        self.access_counts = {}  # memory_id -> count
        self.last_access = {}    # memory_id -> timestamp
        self.importance_boost = {}  # memory_id -> boost factor
    
    def record_access(self, memory_id: str):
        """Запись доступа к воспоминанию."""
        self.access_counts[memory_id] = self.access_counts.get(memory_id, 0) + 1
        self.last_access[memory_id] = time.time()
    
    def calculate_retention(self, memory_id: str, base_importance: float) -> float:
        """Вычисление вероятности сохранения воспоминания.
        
        Args:
            memory_id: ID воспоминания
            base_importance: Базовая важность (0-1)
            
        Returns:
            Retention score (0-1), где 1 = полное сохранение
        """
        now = time.time()
        last_access_time = self.last_access.get(memory_id, now)
        time_since_access = now - last_access_time
        
        # Кривая забывания Эббингауза
        decay_factor = math.exp(-time_since_access / self.half_life_seconds)
        
        # Частота доступа повышает retention (логарифмически)
        access_count = self.access_counts.get(memory_id, 0)
        access_boost = math.log1p(access_count) * 0.1
        
        # Важность воспоминания
        importance = base_importance + self.importance_boost.get(memory_id, 0.0)
        importance = min(1.0, importance)
        
        # Комбинируем факторы
        retention = decay_factor * (1.0 + access_boost) * importance
        return min(1.0, retention)
    
    def should_forget(self, memory_id: str, base_importance: float, threshold: float = 0.1) -> bool:
        """Решение о забывании воспоминания.
        
        Args:
            memory_id: ID воспоминания
            base_importance: Базовая важность
            threshold: Порог retention для забывания
            
        Returns:
            True если воспоминание должно быть забыто
        """
        retention = self.calculate_retention(memory_id, base_importance)
        return retention < threshold
    
    def boost_importance(self, memory_id: str, boost: float):
        """Повышение важности воспоминания (консолидация)."""
        current = self.importance_boost.get(memory_id, 0.0)
        self.importance_boost[memory_id] = min(0.5, current + boost)
    
    def get_stats(self) -> dict:
        """Статистика decay tracker."""
        return {
            "tracked_memories": len(self.access_counts),
            "total_accesses": sum(self.access_counts.values()),
            "avg_access_count": sum(self.access_counts.values()) / max(1, len(self.access_counts)),
            "boosted_memories": len(self.importance_boost)
        }
