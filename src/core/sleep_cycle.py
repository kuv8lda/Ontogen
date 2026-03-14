"""Sleep cycle and memory consolidation.

T-NATURAL-004: Периодическая консолидация памяти и эмоциональная перезагрузка.

Философия:
- Человеческий мозг консолидирует память во время сна
- Важные воспоминания переносятся в долгосрочную память
- Эмоциональная "перезагрузка" — регрессия к среднему
- Связывание похожих воспоминаний
"""


class SleepCycle:
    """Моделирование сна и консолидации памяти."""
    
    def __init__(self, sleep_every_n_cycles: int = 100):
        """
        Args:
            sleep_every_n_cycles: Частота сна (default 100 циклов)
        """
        self.sleep_every = sleep_every_n_cycles
        self.cycles_since_sleep = 0
        self.total_sleep_cycles = 0
    
    def should_sleep(self, internal_state: dict) -> bool:
        """Решение о необходимости сна.
        
        Args:
            internal_state: Словарь с arousal, curiosity
            
        Returns:
            True если пора спать
        """
        self.cycles_since_sleep += 1
        
        # Принудительный сон каждые N циклов
        if self.cycles_since_sleep >= self.sleep_every:
            return True
        
        # Ранний сон при истощении
        arousal = float(internal_state.get('arousal', 0.3))
        curiosity = float(internal_state.get('curiosity', 0.5))
        
        if arousal < 0.15 and curiosity < 0.2:
            return True
        
        return False
    
    def consolidate_memory(self, memory, internal_state: dict, decay_tracker=None) -> dict:
        """Консолидация памяти во время сна.
        
        Args:
            memory: Memory объект
            internal_state: Словарь внутреннего состояния
            decay_tracker: MemoryDecayTracker (optional)
            
        Returns:
            Статистика консолидации
        """
        stats = {
            "consolidated_count": 0,
            "forgotten_count": 0,
            "linked_clusters": 0
        }
        
        # 1. Консолидация важных воспоминаний
        if decay_tracker:
            recent = memory.get_recent_memories(50) if hasattr(memory, 'get_recent_memories') else []
            
            for mem in recent:
                importance = float(mem.get('metadata', {}).get('importance', 0.5))
                if importance > 0.7:
                    decay_tracker.boost_importance(mem.get('id', ''), boost=0.2)
                    stats["consolidated_count"] += 1
        
        # 2. Забывание неважных воспоминаний
        if decay_tracker and hasattr(memory, 'get_all_memories'):
            all_memories = memory.get_all_memories()
            
            for mem in all_memories[:100]:  # Ограничиваем для производительности
                mem_id = mem.get('id', '')
                importance = float(mem.get('metadata', {}).get('importance', 0.5))
                
                if decay_tracker.should_forget(mem_id, importance, threshold=0.1):
                    stats["forgotten_count"] += 1
        
        # 3. Эмоциональная перезагрузка
        self._emotional_reset(internal_state)
        
        self.cycles_since_sleep = 0
        self.total_sleep_cycles += 1
        
        return stats
    
    def _emotional_reset(self, internal_state: dict):
        """Эмоциональная перезагрузка — регрессия к среднему."""
        # Arousal снижается к базовому уровню
        internal_state['arousal'] = 0.3
        
        # Curiosity восстанавливается
        internal_state['curiosity'] = 0.5
        
        # Mood регрессирует к среднему
        current_mood = internal_state.get('mood', 0.5)
        internal_state['mood'] = (current_mood + 0.5) / 2
    
    def get_stats(self) -> dict:
        """Статистика sleep cycle."""
        return {
            "total_sleep_cycles": self.total_sleep_cycles,
            "cycles_since_sleep": self.cycles_since_sleep,
            "next_sleep_in": max(0, self.sleep_every - self.cycles_since_sleep)
        }
