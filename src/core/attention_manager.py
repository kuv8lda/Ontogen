"""Attention manager with limited capacity.

T-NATURAL-005: Динамический фокус внимания с ограниченной ёмкостью.

Философия:
- Человеческое внимание ограничено (7±2 объекта)
- Фокус динамически смещается
- Нерелевантная информация игнорируется
- Эмоциональная значимость привлекает внимание
"""


class AttentionManager:
    """Управление фокусом внимания."""
    
    def __init__(self, base_capacity: int = 5):
        """
        Args:
            base_capacity: Базовая ёмкость внимания (default 5)
        """
        self.base_capacity = base_capacity
        self.current_focus = []
        self.ignored_topics = set()
    
    def calculate_attention_capacity(self, internal_state: dict) -> int:
        """Динамическая ёмкость внимания.
        
        Args:
            internal_state: Словарь с arousal, curiosity
            
        Returns:
            Текущая ёмкость внимания (2-10)
        """
        arousal = float(internal_state.get('arousal', 0.3))
        curiosity = float(internal_state.get('curiosity', 0.5))
        
        # Высокое возбуждение → узкий фокус
        # Низкое возбуждение → широкий фокус
        capacity = self.base_capacity * (1.0 + (0.5 - arousal) * 0.5)
        
        # Высокое любопытство → расширение фокуса
        capacity *= (1.0 + curiosity * 0.3)
        
        return int(max(2, min(10, capacity)))
    
    def filter_memories(self, memories: list, query: str, internal_state: dict) -> list:
        """Фильтрация воспоминаний через призму внимания.
        
        Args:
            memories: Список воспоминаний
            query: Запрос
            internal_state: Словарь состояния
            
        Returns:
            Отфильтрованный список воспоминаний
        """
        capacity = self.calculate_attention_capacity(internal_state)
        
        # Удаляем игнорируемые темы
        filtered = [m for m in memories if not self._is_ignored(m)]
        
        # Сортируем по attention score
        scored = [(m, self._attention_score(m, query, internal_state)) 
                  for m in filtered]
        scored.sort(key=lambda x: x[1], reverse=True)
        
        return [m for m, score in scored[:capacity]]
    
    def _attention_score(self, memory: dict, query: str, internal_state: dict) -> float:
        """Оценка привлечения внимания.
        
        Args:
            memory: Воспоминание
            query: Запрос
            internal_state: Состояние
            
        Returns:
            Attention score (0-1+)
        """
        # Базовая релевантность
        relevance = memory.get('relevance', 0.5)
        
        # Эмоциональная значимость
        valence = memory.get('metadata', {}).get('valence', 0.5)
        emotional_weight = abs(float(valence) - 0.5) * 2
        
        # Новизна
        novelty = memory.get('novelty', 0.5)
        
        # Текущее эмоциональное состояние влияет на вес
        arousal = float(internal_state.get('arousal', 0.3))
        
        return relevance * (1.0 + emotional_weight * arousal + novelty * 0.3)
    
    def _is_ignored(self, memory: dict) -> bool:
        """Проверка игнорирования темы."""
        topic = memory.get('metadata', {}).get('topic', '')
        return topic in self.ignored_topics
    
    def ignore_topic(self, topic: str):
        """Добавить тему в игнорируемые."""
        self.ignored_topics.add(topic)
    
    def clear_ignored(self):
        """Очистить игнорируемые темы."""
        self.ignored_topics.clear()
