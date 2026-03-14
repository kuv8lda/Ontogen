"""Topic Transition Smoothing (T-P4-053)

Smooth topic changes through intermediate semantic windows.
"""
import logging
from typing import List, Optional, Dict
import numpy as np

logger = logging.getLogger(__name__)


class TopicTransition:
    """Manages smooth transitions between topics."""
    
    def __init__(self, transition_steps: int = 3):
        self.transition_steps = transition_steps
        self.current_topic: Optional[np.ndarray] = None
        self.target_topic: Optional[np.ndarray] = None
        self.transition_path: List[np.ndarray] = []
        self.step_index = 0
    
    def start_transition(self, from_embedding: np.ndarray, 
                        to_embedding: np.ndarray) -> None:
        """Start smooth transition between topics.
        
        Args:
            from_embedding: Current topic embedding
            to_embedding: Target topic embedding
        """
        self.current_topic = from_embedding
        self.target_topic = to_embedding
        self.step_index = 0
        
        # Generate intermediate points via linear interpolation
        self.transition_path = []
        for i in range(1, self.transition_steps + 1):
            alpha = i / (self.transition_steps + 1)
            intermediate = (1 - alpha) * from_embedding + alpha * to_embedding
            # Normalize
            norm = np.linalg.norm(intermediate)
            if norm > 0:
                intermediate = intermediate / norm
            self.transition_path.append(intermediate)
        
        logger.info("topic_transition.started", extra={
            "steps": self.transition_steps,
            "distance": float(np.linalg.norm(to_embedding - from_embedding))
        })
    
    def get_next_step(self) -> Optional[np.ndarray]:
        """Get next intermediate embedding in transition.
        
        Returns:
            Intermediate embedding or None if transition complete
        """
        if self.step_index >= len(self.transition_path):
            return None
        
        step = self.transition_path[self.step_index]
        self.step_index += 1
        
        logger.debug("topic_transition.step", extra={
            "step": self.step_index,
            "total": len(self.transition_path)
        })
        
        return step
    
    def is_complete(self) -> bool:
        """Check if transition is complete."""
        return self.step_index >= len(self.transition_path)
    
    def get_progress(self) -> float:
        """Get transition progress [0, 1]."""
        if not self.transition_path:
            return 1.0
        return self.step_index / len(self.transition_path)


class AdaptiveTransition:
    """Adaptive transition based on semantic distance."""
    
    def calculate_steps(self, from_embedding: np.ndarray,
                       to_embedding: np.ndarray,
                       min_steps: int = 2,
                       max_steps: int = 5) -> int:
        """Calculate optimal transition steps based on distance.
        
        Args:
            from_embedding: Start embedding
            to_embedding: End embedding
            min_steps: Minimum steps
            max_steps: Maximum steps
            
        Returns:
            Number of transition steps
        """
        distance = np.linalg.norm(to_embedding - from_embedding)
        
        # Map distance to steps: small distance = fewer steps
        # Assume distance range [0, 2] (normalized embeddings)
        normalized_dist = min(distance / 2.0, 1.0)
        steps = int(min_steps + (max_steps - min_steps) * normalized_dist)
        
        return steps
    
    def create_smooth_path(self, from_embedding: np.ndarray,
                          to_embedding: np.ndarray,
                          steps: int,
                          method: str = "slerp") -> List[np.ndarray]:
        """Create smooth interpolation path.
        
        Args:
            from_embedding: Start
            to_embedding: End
            steps: Number of intermediate steps
            method: Interpolation method ('linear' or 'slerp')
            
        Returns:
            List of intermediate embeddings
        """
        if method == "slerp":
            return self._slerp_path(from_embedding, to_embedding, steps)
        else:
            return self._linear_path(from_embedding, to_embedding, steps)
    
    def _linear_path(self, start: np.ndarray, end: np.ndarray, 
                    steps: int) -> List[np.ndarray]:
        """Linear interpolation path."""
        path = []
        for i in range(1, steps + 1):
            alpha = i / (steps + 1)
            point = (1 - alpha) * start + alpha * end
            norm = np.linalg.norm(point)
            if norm > 0:
                point = point / norm
            path.append(point)
        return path
    
    def _slerp_path(self, start: np.ndarray, end: np.ndarray,
                   steps: int) -> List[np.ndarray]:
        """Spherical linear interpolation (SLERP) path."""
        # Normalize
        start_norm = start / np.linalg.norm(start)
        end_norm = end / np.linalg.norm(end)
        
        # Calculate angle
        dot = np.dot(start_norm, end_norm)
        dot = np.clip(dot, -1.0, 1.0)
        omega = np.arccos(dot)
        
        if omega < 1e-6:  # Too close, use linear
            return self._linear_path(start, end, steps)
        
        path = []
        sin_omega = np.sin(omega)
        
        for i in range(1, steps + 1):
            alpha = i / (steps + 1)
            coef_start = np.sin((1 - alpha) * omega) / sin_omega
            coef_end = np.sin(alpha * omega) / sin_omega
            point = coef_start * start_norm + coef_end * end_norm
            path.append(point)
        
        return path
