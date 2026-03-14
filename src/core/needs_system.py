"""Needs System: Natural probabilistic needs without hard thresholds (T-AUTONOMOUS-001)"""
import time
from typing import Dict, Optional


class NeedsSystem:
    """Natural needs system with continuous decay and probabilistic influence.
    
    Philosophy: No hard thresholds. Needs influence behavior probabilistically.
    """
    
    def __init__(self, decay_rate: float = 0.01):
        """Initialize needs at full satisfaction.
        
        Args:
            decay_rate: Decay per second (default 0.01 = 1% per second)
        """
        self.needs = {
            'energy': 1.0,      # Physical energy
            'coherence': 1.0,   # Cognitive coherence
            'connection': 1.0,  # Social connection
            'expression': 1.0,  # Creative expression
            'meaning': 1.0      # Search for meaning
        }
        self.decay_rate = decay_rate
        self.last_update = time.time()
    
    def update(self, dt: Optional[float] = None, context: Optional[Dict] = None) -> Dict:
        """Update needs with decay and contextual restoration.
        
        Args:
            dt: Time delta in seconds (auto-calculated if None)
            context: Contextual factors for restoration
            
        Returns:
            Current needs state
        """
        if dt is None:
            now = time.time()
            dt = now - self.last_update
            self.last_update = now
        
        # Decay all needs
        for need in self.needs:
            self.needs[need] = max(0.0, self.needs[need] - self.decay_rate * dt)
        
        # Contextual restoration
        if context:
            # Energy восстанавливается при низком arousal (отдых)
            if context.get('arousal', 0.5) < 0.3:
                self.needs['energy'] = min(1.0, self.needs['energy'] + 0.02 * dt)
            
            # Coherence восстанавливается при успешных действиях
            if context.get('action_success', False):
                self.needs['coherence'] = min(1.0, self.needs['coherence'] + 0.05)
            
            # Connection восстанавливается при социальном взаимодействии
            if context.get('social_interaction', False):
                self.needs['connection'] = min(1.0, self.needs['connection'] + 0.1)
            
            # Expression восстанавливается при творчестве
            if context.get('creative_act', False):
                self.needs['expression'] = min(1.0, self.needs['expression'] + 0.15)
            
            # Meaning восстанавливается при достижении целей
            if context.get('goal_achieved', False):
                self.needs['meaning'] = min(1.0, self.needs['meaning'] + 0.08)
        
        return self.needs.copy()
    
    def get_discomfort(self) -> float:
        """Calculate continuous discomfort level (no thresholds).
        
        Returns:
            Discomfort 0..1 (0 = all needs satisfied, 1 = all needs depleted)
        """
        return 1.0 - (sum(self.needs.values()) / len(self.needs))
    
    def get_dominant_need(self) -> str:
        """Get need with lowest satisfaction (most pressing).
        
        Returns:
            Name of dominant need
        """
        return min(self.needs.items(), key=lambda x: x[1])[0]
    
    def restore_need(self, need: str, amount: float):
        """Manually restore a specific need.
        
        Args:
            need: Need name
            amount: Restoration amount (0..1)
        """
        if need in self.needs:
            self.needs[need] = min(1.0, self.needs[need] + amount)
