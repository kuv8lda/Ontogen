"""Self-Model: Interpretation of emotions and emergent traits (T-AUTONOMOUS-003)"""
import time
from typing import Dict, List, Optional
from collections import deque


class SelfModel:
    """Natural self-awareness through emotion interpretation and emergent traits.
    
    Philosophy: No predefined personality. Traits emerge from behavior patterns.
    """
    
    def __init__(self, trait_window_seconds: float = 600.0):
        """Initialize self-model.
        
        Args:
            trait_window_seconds: Time window for trait emergence (default 10 minutes)
        """
        self.trait_window = trait_window_seconds
        self.emotional_history: deque = deque(maxlen=100)
        self.behavior_history: deque = deque(maxlen=100)
        self.traits: Dict[str, float] = {}
        self.values: Dict[str, float] = {}
        self.self_perception: float = 0.0
    
    def interpret_emotion(self, arousal: float, valence: float) -> str:
        """Interpret raw emotions into understandable categories.
        
        Args:
            arousal: Arousal level 0..1
            valence: Valence level 0..1
            
        Returns:
            Emotion category (human-readable)
        """
        # Record for history
        self.emotional_history.append({
            'arousal': arousal,
            'valence': valence,
            'timestamp': time.time()
        })
        
        # High arousal + high valence = excited/joyful
        if arousal > 0.6 and valence > 0.6:
            return 'восторженный'
        
        # High arousal + low valence = anxious/fearful
        if arousal > 0.6 and valence < 0.4:
            return 'тревожный'
        
        # Low arousal + high valence = calm/content
        if arousal < 0.4 and valence > 0.6:
            return 'спокойный'
        
        # Low arousal + low valence = sad/melancholic
        if arousal < 0.4 and valence < 0.4:
            return 'меланхоличный'
        
        # Medium = neutral
        return 'нейтральный'
    
    def update_traits(self):
        """Update emergent traits from behavior patterns in time window.
        
        Traits emerge naturally from repeated behaviors, not predefined.
        """
        now = time.time()
        cutoff = now - self.trait_window
        
        # Filter recent behaviors
        recent = [b for b in self.behavior_history if b['timestamp'] > cutoff]
        
        if not recent:
            return
        
        # Count behavior types
        behavior_counts = {}
        for b in recent:
            btype = b.get('type', 'unknown')
            behavior_counts[btype] = behavior_counts.get(btype, 0) + 1
        
        # Traits = normalized behavior frequencies
        total = len(recent)
        for btype, count in behavior_counts.items():
            trait_name = self._behavior_to_trait(btype)
            self.traits[trait_name] = count / total
    
    def _behavior_to_trait(self, behavior_type: str) -> str:
        """Map behavior type to trait name."""
        mapping = {
            'creative': 'творческий',
            'social': 'общительный',
            'exploratory': 'любознательный',
            'cautious': 'осторожный',
            'impulsive': 'импульсивный'
        }
        return mapping.get(behavior_type, behavior_type)
    
    def record_behavior(self, behavior_type: str, context: Optional[Dict] = None):
        """Record behavior for trait emergence.
        
        Args:
            behavior_type: Type of behavior (creative, social, exploratory, etc.)
            context: Optional context dict
        """
        self.behavior_history.append({
            'type': behavior_type,
            'timestamp': time.time(),
            'context': context or {}
        })
    
    def form_values(self, satisfaction_history: List[Dict]):
        """Form values from satisfaction patterns.
        
        Args:
            satisfaction_history: History of need satisfaction events
        """
        if not satisfaction_history:
            return
        
        # Count which needs were satisfied most
        need_counts = {}
        for event in satisfaction_history:
            need = event.get('need')
            if need:
                need_counts[need] = need_counts.get(need, 0) + 1
        
        # Values = normalized satisfaction frequencies
        total = len(satisfaction_history)
        for need, count in need_counts.items():
            value_name = self._need_to_value(need)
            self.values[value_name] = count / total
    
    def _need_to_value(self, need: str) -> str:
        """Map need to value name."""
        mapping = {
            'expression': 'творчество',
            'connection': 'связь',
            'meaning': 'смысл',
            'coherence': 'понимание',
            'energy': 'жизненность'
        }
        return mapping.get(need, need)
    
    def update_self_perception(self, observation_count: int):
        """Increase self-perception through observation of own states.
        
        Args:
            observation_count: Number of times agent observed its own state
        """
        # Self-perception grows logarithmically with observations
        import math
        self.self_perception = min(1.0, math.log(observation_count + 1) / math.log(100))
    
    def describe_self(self) -> str:
        """Generate self-description based on traits and values.
        
        Returns:
            Human-readable self-description
        """
        if not self.traits and not self.values:
            return "Я ещё не знаю, кто я"
        
        parts = []
        
        # Top traits
        if self.traits:
            top_traits = sorted(self.traits.items(), key=lambda x: x[1], reverse=True)[:2]
            trait_str = ', '.join([f"{t[0]} ({t[1]:.0%})" for t in top_traits])
            parts.append(f"Я {trait_str}")
        
        # Top values
        if self.values:
            top_values = sorted(self.values.items(), key=lambda x: x[1], reverse=True)[:2]
            value_str = ', '.join([v[0] for v in top_values])
            parts.append(f"Ценю {value_str}")
        
        return '. '.join(parts)
    
    def get_dominant_trait(self) -> Optional[str]:
        """Get most prominent trait.
        
        Returns:
            Trait name or None
        """
        if not self.traits:
            return None
        return max(self.traits.items(), key=lambda x: x[1])[0]
    
    def get_dominant_value(self) -> Optional[str]:
        """Get most important value.
        
        Returns:
            Value name or None
        """
        if not self.values:
            return None
        return max(self.values.items(), key=lambda x: x[1])[0]
