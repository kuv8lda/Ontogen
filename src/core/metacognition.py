"""
Metacognition Module (T-AUTONOMOUS-004)
Thinking about thinking - natural probabilistic model.
"""
import time
import math
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field


@dataclass
class ThoughtRecord:
    """Single thought/decision record."""
    timestamp: float
    thought_type: str  # decision, reflection, observation, question
    content: str
    confidence: float  # 0..1
    outcome_quality: Optional[float] = None  # set later, 0..1
    
    def age_seconds(self) -> float:
        return time.time() - self.timestamp


@dataclass
class CognitivePattern:
    """Emergent cognitive pattern."""
    pattern_type: str
    frequency: float  # 0..1
    success_rate: float  # 0..1
    last_seen: float = field(default_factory=time.time)


class Metacognition:
    """
    Natural metacognition without hard thresholds.
    Tracks thinking, evaluates decisions, discovers patterns.
    """
    
    def __init__(self, history_window: float = 600.0):
        self.history_window = history_window  # 10 min
        self.thought_history: List[ThoughtRecord] = []
        self.patterns: Dict[str, CognitivePattern] = {}
        
    def record_thought(
        self,
        thought_type: str,
        content: str,
        confidence: float
    ) -> None:
        """Record a thought/decision."""
        record = ThoughtRecord(
            timestamp=time.time(),
            thought_type=thought_type,
            content=content,
            confidence=max(0.0, min(1.0, confidence))
        )
        self.thought_history.append(record)
        self._cleanup_old_thoughts()
        
    def evaluate_outcome(self, thought_index: int, quality: float) -> None:
        """Evaluate outcome of a past thought."""
        if 0 <= thought_index < len(self.thought_history):
            self.thought_history[thought_index].outcome_quality = max(0.0, min(1.0, quality))
            
    def get_confidence_trend(self) -> float:
        """
        Get recent confidence trend.
        Returns: -1..1 (negative = declining, positive = growing)
        """
        recent = self._get_recent_thoughts()
        if len(recent) < 2:
            return 0.0
            
        # Compare first half vs second half
        mid = len(recent) // 2
        first_half = sum(t.confidence for t in recent[:mid]) / mid
        second_half = sum(t.confidence for t in recent[mid:]) / (len(recent) - mid)
        
        return second_half - first_half
        
    def get_decision_quality(self) -> float:
        """
        Average quality of evaluated decisions.
        Returns: 0..1
        """
        evaluated = [t for t in self._get_recent_thoughts() 
                    if t.outcome_quality is not None]
        if not evaluated:
            return 0.5  # neutral
            
        return sum(t.outcome_quality for t in evaluated) / len(evaluated)
        
    def should_reflect(self, base_probability: float = 0.1) -> bool:
        """
        Probabilistic reflection trigger.
        Higher probability when:
        - Confidence declining
        - Decision quality low
        - Many recent thoughts (cognitive load)
        """
        import random
        
        confidence_trend = self.get_confidence_trend()
        decision_quality = self.get_decision_quality()
        recent = self._get_recent_thoughts()
        cognitive_load = min(1.0, len(recent) / 20.0)  # normalize to 0..1
        
        # Boost probability when struggling
        uncertainty_factor = 1.0 - decision_quality
        decline_factor = max(0.0, -confidence_trend)  # only negative trend
        
        p = base_probability * (1.0 + uncertainty_factor + decline_factor + cognitive_load * 0.5)
        p = min(1.0, p)
        
        return random.random() < p
        
    def discover_patterns(self) -> List[CognitivePattern]:
        """
        Discover emergent cognitive patterns.
        Returns patterns sorted by frequency.
        """
        recent = self._get_recent_thoughts()
        if len(recent) < 3:
            return []
            
        # Count thought types
        type_counts: Dict[str, List[ThoughtRecord]] = {}
        for t in recent:
            type_counts.setdefault(t.thought_type, []).append(t)
            
        # Calculate patterns
        patterns = []
        for thought_type, thoughts in type_counts.items():
            frequency = len(thoughts) / len(recent)
            
            # Success rate from evaluated thoughts
            evaluated = [t for t in thoughts if t.outcome_quality is not None]
            success_rate = (sum(t.outcome_quality for t in evaluated) / len(evaluated)
                          if evaluated else 0.5)
            
            pattern = CognitivePattern(
                pattern_type=thought_type,
                frequency=frequency,
                success_rate=success_rate,
                last_seen=max(t.timestamp for t in thoughts)
            )
            patterns.append(pattern)
            
            # Update stored patterns
            self.patterns[thought_type] = pattern
            
        return sorted(patterns, key=lambda p: p.frequency, reverse=True)
        
    def get_metacognitive_state(self) -> Dict:
        """Get current metacognitive state."""
        recent = self._get_recent_thoughts()
        patterns = self.discover_patterns()
        
        return {
            'thought_count': len(recent),
            'confidence_trend': self.get_confidence_trend(),
            'decision_quality': self.get_decision_quality(),
            'cognitive_load': min(1.0, len(recent) / 20.0),
            'dominant_pattern': patterns[0].pattern_type if patterns else None,
            'pattern_count': len(patterns)
        }
        
    def describe_thinking(self) -> str:
        """Natural language description of thinking process."""
        state = self.get_metacognitive_state()
        
        # Confidence trend
        trend = state['confidence_trend']
        if trend > 0.2:
            confidence_desc = "уверенность растёт"
        elif trend < -0.2:
            confidence_desc = "уверенность падает"
        else:
            confidence_desc = "уверенность стабильна"
            
        # Decision quality
        quality = state['decision_quality']
        if quality > 0.7:
            quality_desc = "решения удачные"
        elif quality < 0.4:
            quality_desc = "решения сомнительные"
        else:
            quality_desc = "решения средние"
            
        # Cognitive load
        load = state['cognitive_load']
        if load > 0.7:
            load_desc = "много мыслей"
        elif load < 0.3:
            load_desc = "мало мыслей"
        else:
            load_desc = "умеренная активность"
            
        parts = [confidence_desc, quality_desc, load_desc]
        
        if state['dominant_pattern']:
            parts.append(f"преобладает {state['dominant_pattern']}")
            
        return ", ".join(parts)
        
    def _get_recent_thoughts(self) -> List[ThoughtRecord]:
        """Get thoughts within history window."""
        cutoff = time.time() - self.history_window
        return [t for t in self.thought_history if t.timestamp >= cutoff]
        
    def _cleanup_old_thoughts(self) -> None:
        """Remove thoughts outside window."""
        cutoff = time.time() - self.history_window
        self.thought_history = [t for t in self.thought_history 
                               if t.timestamp >= cutoff]
