"""
Emergent Height: Z-coordinate from semantic relationships (T-P4-049 Phase 5 Z-axis)

Height emerges from semantic gravity, not imposed externally.
"""
import numpy as np
import logging
from typing import List, Optional, Dict
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class GravityCenter:
    """Gravitational anchor in semantic space."""
    center: np.ndarray
    label: str
    strength: float = 1.0


class EmergentHeight:
    """Calculate Z-coordinate from semantic relationships.
    
    Z emerges from:
    1. Semantic gravity toward earth/sky anchors
    2. Abstraction level (semantic density)
    3. Emotional buoyancy
    """
    
    def __init__(self):
        self.earth_center: Optional[np.ndarray] = None
        self.sky_center: Optional[np.ndarray] = None
        self.is_calibrated = False
        self.calibration_points = []
        
    def auto_calibrate(self, points: List['MemoryPoint']) -> None:
        """Auto-calibrate gravity centers from first N points.
        
        Args:
            points: List of MemoryPoint with embeddings
        """
        if len(points) < 20:
            logger.warning("emergent_height.calibration.insufficient_points", extra={"count": len(points)})
            return
        
        embeddings = np.array([p.embedding for p in points])
        
        # Find concrete cluster (earth): low abstraction words
        concrete_scores = [self._estimate_concreteness(p.topic_text) for p in points]
        concrete_indices = np.argsort(concrete_scores)[:len(points)//3]
        self.earth_center = np.mean(embeddings[concrete_indices], axis=0)
        
        # Find abstract cluster (sky): high abstraction words
        abstract_indices = np.argsort(concrete_scores)[-len(points)//3:]
        self.sky_center = np.mean(embeddings[abstract_indices], axis=0)
        
        self.is_calibrated = True
        self.calibration_points = points
        
        logger.info("emergent_height.calibrated", extra={
            "num_points": len(points),
            "earth_samples": len(concrete_indices),
            "sky_samples": len(abstract_indices)
        })
    
    def calculate_z(self, embedding: np.ndarray, topic_text: str = "", 
                   emotional_state: Optional[Dict] = None) -> float:
        """Calculate emergent Z-coordinate.
        
        Args:
            embedding: Semantic vector (768-dim)
            topic_text: Text for abstraction heuristics
            emotional_state: Optional state dict with valence/arousal
            
        Returns:
            Z coordinate in [-1, 1] range
        """
        if not self.is_calibrated:
            return 0.0  # Neutral until calibrated
        
        # 1. Gravity toward anchors (60% weight)
        earth_gravity = self._gravity_toward(embedding, self.earth_center)
        sky_gravity = self._gravity_toward(embedding, self.sky_center)
        gravity_component = (sky_gravity - earth_gravity) * 0.6
        
        # 2. Abstraction level (30% weight)
        abstraction = self._calculate_abstraction(embedding, topic_text)
        abstraction_component = abstraction * 0.3
        
        # 3. Emotional buoyancy (10% weight)
        buoyancy = self._calculate_buoyancy(emotional_state) if emotional_state else 0.0
        buoyancy_component = buoyancy * 0.1
        
        z = gravity_component + abstraction_component + buoyancy_component
        
        # Clamp to [-1, 1]
        return max(-1.0, min(1.0, z))
    
    def _gravity_toward(self, vector: np.ndarray, anchor: np.ndarray) -> float:
        """Calculate semantic gravity (cosine similarity).
        
        Returns:
            Gravity in [-1, 1] range
        """
        dot = np.dot(vector, anchor)
        norm_v = np.linalg.norm(vector)
        norm_a = np.linalg.norm(anchor)
        
        if norm_v == 0 or norm_a == 0:
            return 0.0
        
        return dot / (norm_v * norm_a)
    
    def _calculate_abstraction(self, embedding: np.ndarray, topic_text: str) -> float:
        """Calculate abstraction level via semantic density.
        
        High density (many similar concepts nearby) = concrete
        Low density (isolated) = abstract
        
        Returns:
            Abstraction in [-1, 1] range
        """
        if not self.calibration_points:
            return 0.0
        
        # Measure distance to nearest neighbors
        distances = []
        for point in self.calibration_points[:50]:  # Sample for speed
            dist = np.linalg.norm(embedding - point.embedding)
            distances.append(dist)
        
        if not distances:
            return 0.0
        
        # Low avg distance = high density = concrete = negative Z
        # High avg distance = low density = abstract = positive Z
        avg_dist = np.mean(distances)
        median_dist = np.median([np.linalg.norm(p.embedding - self.calibration_points[0].embedding) 
                                 for p in self.calibration_points[1:50]])
        
        # Normalize: above median = abstract, below = concrete
        if median_dist == 0:
            return 0.0
        
        abstraction = (avg_dist - median_dist) / median_dist
        return np.tanh(abstraction)  # Soft clamp to [-1, 1]
    
    def _calculate_buoyancy(self, state: Dict) -> float:
        """Calculate emotional buoyancy.
        
        High valence + low arousal = light/floating = positive Z
        Low valence + high arousal = heavy/sinking = negative Z
        
        Returns:
            Buoyancy in [-1, 1] range
        """
        valence = state.get("valence", 0.5)
        arousal = state.get("arousal", 0.5)
        
        # Normalize to [-1, 1]
        valence_norm = (valence - 0.5) * 2
        arousal_norm = (arousal - 0.5) * 2
        
        # Light = high valence, low arousal
        # Heavy = low valence, high arousal
        buoyancy = valence_norm - arousal_norm * 0.5
        
        return np.tanh(buoyancy)
    
    def _estimate_concreteness(self, text: str) -> float:
        """Heuristic: short common words = concrete, long rare words = abstract.
        
        Returns:
            Concreteness score (higher = more concrete)
        """
        if not text:
            return 0.5
        
        words = text.lower().split()
        if not words:
            return 0.5
        
        # Short words = concrete
        avg_length = np.mean([len(w) for w in words])
        length_score = 1.0 / (1.0 + avg_length / 5.0)  # Normalize
        
        return length_score
    
    def recalibrate(self, all_points: List['MemoryPoint']) -> None:
        """Recalibrate gravity centers with accumulated data.
        
        Args:
            all_points: All accumulated points
        """
        if len(all_points) < 50:
            return
        
        # Use last 100 points for recalibration
        recent_points = all_points[-100:]
        self.auto_calibrate(recent_points)
        
        logger.info("emergent_height.recalibrated", extra={"total_points": len(all_points)})
