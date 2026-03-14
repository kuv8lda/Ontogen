"""Smooth Window Manager: Overlapping windows with fade zones (T-P4-049 Phase 5.3)"""
import logging
from typing import List, Tuple
from collections import deque
import numpy as np

logger = logging.getLogger(__name__)


class SmoothWindowManager:
    """Manages overlapping semantic windows with fade zones."""
    
    def __init__(self, base_radius: float = 5.0, fade_multiplier: float = 1.5, 
                 context_buffer_size: int = 15):
        self.base_radius = base_radius
        self.fade_multiplier = fade_multiplier
        self.context_buffer_size = context_buffer_size
        self.context_buffer = deque(maxlen=context_buffer_size)
    
    def get_context(self, center_point, all_points: List) -> List:
        """Get visible points including fade zone and recent context.
        
        Args:
            center_point: Current position (MemoryPoint)
            all_points: All available points
            
        Returns:
            List of visible points (includes fade zone + context buffer)
        """
        if not center_point:
            return []
        
        visible = []
        cx, cy = center_point.x, center_point.y
        fade_radius = self.base_radius * self.fade_multiplier
        
        # Get points within fade zone
        for point in all_points:
            distance = np.sqrt((point.x - cx)**2 + (point.y - cy)**2)
            if distance <= fade_radius:
                visible.append(point)
        
        # Add recent context buffer points
        for point in self.context_buffer:
            if point not in visible:
                visible.append(point)
        
        return visible
    
    def apply_fade_weights(self, center_point, points: List) -> List[Tuple]:
        """Apply fade weights to points based on distance.
        
        Args:
            center_point: Current position
            points: Points to weight
            
        Returns:
            List of (point, weight) tuples
        """
        if not center_point:
            return [(p, 1.0) for p in points]
        
        weighted = []
        cx, cy = center_point.x, center_point.y
        
        for point in points:
            distance = np.sqrt((point.x - cx)**2 + (point.y - cy)**2)
            
            if distance <= self.base_radius:
                # Core zone: full weight
                weight = 1.0
            elif distance <= self.base_radius * self.fade_multiplier:
                # Fade zone: reduced weight
                weight = 0.5
            else:
                # Outside: check if in context buffer
                if point in self.context_buffer:
                    weight = 0.3
                else:
                    weight = 0.0
            
            if weight > 0:
                weighted.append((point, weight))
        
        return weighted
    
    def update_context_buffer(self, point) -> None:
        """Add point to context buffer.
        
        Args:
            point: MemoryPoint to add
        """
        self.context_buffer.append(point)
    
    def get_zone(self, center_point, point) -> str:
        """Determine which zone a point is in.
        
        Args:
            center_point: Current position
            point: Point to check
            
        Returns:
            'core', 'fade', or 'outside'
        """
        if not center_point:
            return 'outside'
        
        distance = np.sqrt((point.x - center_point.x)**2 + (point.y - center_point.y)**2)
        
        if distance <= self.base_radius:
            return 'core'
        elif distance <= self.base_radius * self.fade_multiplier:
            return 'fade'
        else:
            return 'outside'
