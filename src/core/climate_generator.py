"""Climate Generator: Textual environment descriptions (T-P4-049 Phase 5.4)"""
import logging
from typing import Dict, List

logger = logging.getLogger(__name__)


class ClimateGenerator:
    """Generates textual descriptions of the semantic environment."""
    
    def __init__(self):
        self._current_weather = 0.5  # Neutral baseline
    
    def generate(self, internal_state: Dict[str, float], visible_points: List = None) -> str:
        """Generate environment description based on state and visible points.
        
        Args:
            internal_state: Agent's internal state
            visible_points: Points visible in current window
            
        Returns:
            Textual description of environment
        """
        arousal = internal_state.get("arousal", 0.3)
        valence = internal_state.get("valence", 0.5)
        trust = internal_state.get("trust", 0.5)
        curiosity = internal_state.get("curiosity", 0.5)
        
        # Calculate agent weather (60%)
        agent_weather = (valence + (1.0 - arousal) * 0.5) / 1.5
        
        # Calculate environment weather (40%)
        environment_weather = 0.5
        if visible_points:
            # Average mood of visible points
            point_moods = []
            for point in visible_points:
                # Extract valence from metadata if available
                if hasattr(point, 'metadata') and 'sentiment' in point.metadata:
                    point_moods.append((point.metadata['sentiment'] + 1.0) / 2.0)
            
            if point_moods:
                environment_weather = sum(point_moods) / len(point_moods)
        
        # Combine with persistence (70% current, 30% new)
        computed_weather = agent_weather * 0.6 + environment_weather * 0.4
        self._current_weather = self._current_weather * 0.7 + computed_weather * 0.3
        
        # Generate description based on state
        if arousal > 0.7 and valence < 0.3:
            # Scary
            return "Вокруг темно. Слышны звуки диких зверей."
        elif arousal < 0.3 and trust > 0.7:
            # Calm
            return "Тепло и уютно. Рядом горит костёр."
        elif curiosity > 0.7:
            # Curious
            return "Яркий свет освещает новые объекты."
        elif self._current_weather > 0.7:
            # Pleasant
            return "Приятная атмосфера. Лёгкий ветерок."
        elif self._current_weather < 0.3:
            # Gloomy
            return "Пасмурно и сыро. Тяжёлая атмосфера."
        else:
            # Neutral
            return "Спокойная обстановка. Ничего особенного."
    
    def get_current_weather(self) -> float:
        """Get current weather value.
        
        Returns:
            Weather value (0..1)
        """
        return self._current_weather
    
    def reset_weather(self, value: float = 0.5) -> None:
        """Reset weather to specific value.
        
        Args:
            value: New weather value (0..1)
        """
        self._current_weather = max(0.0, min(1.0, value))
