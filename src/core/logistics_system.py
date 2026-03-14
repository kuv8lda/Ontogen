"""Logistics System for Internal World (T-P4-051)

Movement types across semantic terrain with cost calculation.
"""
import logging
from typing import List, Tuple, Optional, Dict
from enum import Enum
import numpy as np

logger = logging.getLogger(__name__)


class MovementType(Enum):
    """Types of movement across terrain."""
    TRAIL = "trail"  # Walking, slow, terrain-dependent
    BRIDGE = "bridge"  # Cross gaps, fixed cost
    ZIPLINE = "zipline"  # Fast descent, height-dependent
    ROAD = "road"  # Fast, low cost, requires construction
    AIRPLANE = "airplane"  # Fastest, ignores terrain, high cost


class LogisticsCalculator:
    """Calculate movement costs between points."""
    
    def __init__(self):
        self.base_costs = {
            MovementType.TRAIL: 1.0,
            MovementType.BRIDGE: 2.0,
            MovementType.ZIPLINE: 1.5,
            MovementType.ROAD: 0.5,
            MovementType.AIRPLANE: 3.0
        }
    
    def calculate_cost(self, start: Tuple[float, float, float], 
                      end: Tuple[float, float, float],
                      movement_type: MovementType) -> float:
        """Calculate movement cost between two points.
        
        Args:
            start: (x, y, z) start point
            end: (x, y, z) end point
            movement_type: Type of movement
            
        Returns:
            Movement cost (lower = better)
        """
        x1, y1, z1 = start
        x2, y2, z2 = end
        
        distance = np.sqrt((x2 - x1)**2 + (y2 - y1)**2)
        height_diff = abs(z2 - z1)
        
        base_cost = self.base_costs[movement_type]
        
        if movement_type == MovementType.TRAIL:
            # Terrain-dependent: steep = expensive
            gradient = height_diff / distance if distance > 0 else 0
            return base_cost * distance * (1 + gradient * 2)
        
        elif movement_type == MovementType.BRIDGE:
            # Fixed cost, ignores distance
            return base_cost * 5
        
        elif movement_type == MovementType.ZIPLINE:
            # Only works downhill
            if z2 >= z1:
                return float('inf')  # Can't zipline uphill
            return base_cost * distance * 0.5
        
        elif movement_type == MovementType.ROAD:
            # Low cost, linear with distance
            return base_cost * distance
        
        elif movement_type == MovementType.AIRPLANE:
            # Ignores terrain, high fixed cost
            return base_cost * 10 + distance * 0.1
        
        return base_cost * distance
    
    def find_best_route(self, start: Tuple[float, float, float],
                       end: Tuple[float, float, float],
                       available_types: List[MovementType]) -> Tuple[MovementType, float]:
        """Find cheapest movement type for route.
        
        Args:
            start: Start point
            end: End point
            available_types: Available movement types
            
        Returns:
            (best_type, cost) tuple
        """
        best_type = available_types[0]
        best_cost = float('inf')
        
        for movement_type in available_types:
            cost = self.calculate_cost(start, end, movement_type)
            if cost < best_cost:
                best_cost = cost
                best_type = movement_type
        
        return best_type, best_cost


class Infrastructure:
    """Manages built infrastructure (roads, bridges)."""
    
    def __init__(self):
        self.roads: List[Tuple[str, str]] = []  # (point_id1, point_id2)
        self.bridges: List[Tuple[str, str]] = []
        self.ziplines: List[Tuple[str, str]] = []
    
    def build_road(self, point_id1: str, point_id2: str, cost: float = 10.0) -> bool:
        """Build road between two points.
        
        Args:
            point_id1: First point ID
            point_id2: Second point ID
            cost: Construction cost
            
        Returns:
            True if built successfully
        """
        if (point_id1, point_id2) in self.roads or (point_id2, point_id1) in self.roads:
            logger.warning("logistics.road_exists", extra={"p1": point_id1, "p2": point_id2})
            return False
        
        self.roads.append((point_id1, point_id2))
        logger.info("logistics.road_built", extra={"p1": point_id1, "p2": point_id2, "cost": cost})
        return True
    
    def build_bridge(self, point_id1: str, point_id2: str, cost: float = 15.0) -> bool:
        """Build bridge between two points."""
        if (point_id1, point_id2) in self.bridges or (point_id2, point_id1) in self.bridges:
            return False
        
        self.bridges.append((point_id1, point_id2))
        logger.info("logistics.bridge_built", extra={"p1": point_id1, "p2": point_id2, "cost": cost})
        return True
    
    def build_zipline(self, point_id1: str, point_id2: str, cost: float = 8.0) -> bool:
        """Build zipline between two points (one-way, downhill)."""
        if (point_id1, point_id2) in self.ziplines:
            return False
        
        self.ziplines.append((point_id1, point_id2))
        logger.info("logistics.zipline_built", extra={"p1": point_id1, "p2": point_id2, "cost": cost})
        return True
    
    def has_road(self, point_id1: str, point_id2: str) -> bool:
        """Check if road exists between points."""
        return (point_id1, point_id2) in self.roads or (point_id2, point_id1) in self.roads
    
    def has_bridge(self, point_id1: str, point_id2: str) -> bool:
        """Check if bridge exists between points."""
        return (point_id1, point_id2) in self.bridges or (point_id2, point_id1) in self.bridges
    
    def has_zipline(self, point_id1: str, point_id2: str) -> bool:
        """Check if zipline exists (directional)."""
        return (point_id1, point_id2) in self.ziplines
    
    def get_available_types(self, point_id1: str, point_id2: str) -> List[MovementType]:
        """Get available movement types between points."""
        types = [MovementType.TRAIL, MovementType.AIRPLANE]  # Always available
        
        if self.has_road(point_id1, point_id2):
            types.append(MovementType.ROAD)
        if self.has_bridge(point_id1, point_id2):
            types.append(MovementType.BRIDGE)
        if self.has_zipline(point_id1, point_id2):
            types.append(MovementType.ZIPLINE)
        
        return types
