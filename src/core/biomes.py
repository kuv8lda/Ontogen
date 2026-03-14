"""Biomes & Locations for Internal World (T-P4-052)

Semantic biomes based on topic clustering and location building.
"""
import logging
from typing import List, Dict, Optional, Tuple
from enum import Enum
import numpy as np

logger = logging.getLogger(__name__)


class BiomeType(Enum):
    """Types of semantic biomes."""
    FOREST = "forest"  # Dense, exploratory topics
    MOUNTAINS = "mountains"  # Abstract, high-level concepts
    DESERT = "desert"  # Sparse, isolated topics
    PLAINS = "plains"  # Common, everyday topics
    OCEAN = "ocean"  # Deep, emotional topics


class LocationType(Enum):
    """Types of buildable locations."""
    CAMP = "camp"  # Temporary rest point
    HOUSE = "house"  # Permanent dwelling
    TOWER = "tower"  # Observation point
    LIBRARY = "library"  # Knowledge storage


class BiomeClassifier:
    """Classifies points into biomes based on emergent semantic properties.
    
    Boundaries are soft and adaptive, not rigid thresholds.
    """
    
    def __init__(self):
        self.z_stats = {'mean': 0.0, 'std': 0.3}  # Adaptive
        self.acc_stats = {'mean': 0.7, 'std': 0.2}
        self.calibrated = False
    
    def calibrate(self, points_data: List[Dict]) -> None:
        """Calibrate boundaries from actual data distribution."""
        if len(points_data) < 10:
            return
        
        z_values = [p.get('z', 0.0) for p in points_data]
        acc_values = [p.get('accessibility', 1.0) for p in points_data]
        
        self.z_stats = {
            'mean': np.mean(z_values),
            'std': max(np.std(z_values), 0.1)
        }
        self.acc_stats = {
            'mean': np.mean(acc_values),
            'std': max(np.std(acc_values), 0.1)
        }
        self.calibrated = True
    
    def classify(self, point_data: Dict) -> BiomeType:
        """Classify point into biome using soft, emergent boundaries.
        
        Args:
            point_data: Dict with x, y, z, embedding, accessibility
            
        Returns:
            BiomeType (dominant biome, but point can be in transition)
        """
        z = point_data.get('z', 0.0)
        accessibility = point_data.get('accessibility', 1.0)
        
        # Normalize relative to distribution
        z_norm = (z - self.z_stats['mean']) / self.z_stats['std']
        acc_norm = (accessibility - self.acc_stats['mean']) / self.acc_stats['std']
        
        # Soft boundaries: calculate affinity to each biome
        affinities = {
            BiomeType.MOUNTAINS: self._mountain_affinity(z_norm, acc_norm),
            BiomeType.OCEAN: self._ocean_affinity(z_norm, acc_norm),
            BiomeType.DESERT: self._desert_affinity(z_norm, acc_norm),
            BiomeType.FOREST: self._forest_affinity(z_norm, acc_norm),
            BiomeType.PLAINS: self._plains_affinity(z_norm, acc_norm)
        }
        
        # Return dominant biome
        return max(affinities, key=affinities.get)
    
    def _mountain_affinity(self, z_norm: float, acc_norm: float) -> float:
        """Mountains: high abstract concepts."""
        return max(0, z_norm) * (1 + acc_norm * 0.2)
    
    def _ocean_affinity(self, z_norm: float, acc_norm: float) -> float:
        """Ocean: deep forgotten concepts."""
        return max(0, -z_norm) * max(0, -acc_norm) * 1.5
    
    def _desert_affinity(self, z_norm: float, acc_norm: float) -> float:
        """Desert: isolated sparse concepts."""
        return max(0, -acc_norm) * (1 - abs(z_norm) * 0.3)
    
    def _forest_affinity(self, z_norm: float, acc_norm: float) -> float:
        """Forest: dense exploratory concepts."""
        return max(0, acc_norm) * (1 - abs(z_norm) * 0.5)
    
    def _plains_affinity(self, z_norm: float, acc_norm: float) -> float:
        """Plains: common everyday concepts (baseline)."""
        return 1.0 - abs(z_norm) * 0.3 - abs(acc_norm) * 0.2
    
    def get_biome_properties(self, biome: BiomeType) -> Dict:
        """Get biome properties.
        
        Returns:
            Dict with movement_cost_multiplier, build_cost_multiplier
        """
        properties = {
            BiomeType.FOREST: {"movement_cost": 1.2, "build_cost": 1.0},
            BiomeType.MOUNTAINS: {"movement_cost": 1.5, "build_cost": 1.3},
            BiomeType.DESERT: {"movement_cost": 1.3, "build_cost": 0.8},
            BiomeType.PLAINS: {"movement_cost": 1.0, "build_cost": 1.0},
            BiomeType.OCEAN: {"movement_cost": 2.0, "build_cost": 1.5}
        }
        return properties.get(biome, {"movement_cost": 1.0, "build_cost": 1.0})


class Location:
    """A built location in the world."""
    
    def __init__(self, location_type: LocationType, point_id: str, 
                 name: str, build_cost: float):
        self.location_type = location_type
        self.point_id = point_id
        self.name = name
        self.build_cost = build_cost
        self.built_at = None
    
    def get_benefits(self) -> Dict:
        """Get location benefits."""
        benefits = {
            LocationType.CAMP: {"rest_bonus": 0.2, "accessibility_boost": 0.1},
            LocationType.HOUSE: {"rest_bonus": 0.5, "accessibility_boost": 0.3},
            LocationType.TOWER: {"visibility_range": 2.0, "accessibility_boost": 0.2},
            LocationType.LIBRARY: {"memory_retention": 0.3, "accessibility_boost": 0.4}
        }
        return benefits.get(self.location_type, {})


class LocationManager:
    """Manages built locations."""
    
    def __init__(self):
        self.locations: Dict[str, Location] = {}
        self.biome_classifier = BiomeClassifier()
        self.points_history = []  # For calibration
    
    def build_location(self, location_type: LocationType, point_id: str,
                      point_data: Dict, name: str) -> Optional[Location]:
        """Build location at point.
        
        Args:
            location_type: Type of location
            point_id: Point ID
            point_data: Point data for biome classification
            name: Location name
            
        Returns:
            Location if built, None if failed
        """
        if point_id in self.locations:
            logger.warning("biomes.location_exists", extra={"point_id": point_id})
            return None
        
        # Track for calibration
        self.points_history.append(point_data)
        if len(self.points_history) >= 20 and not self.biome_classifier.calibrated:
            self.biome_classifier.calibrate(self.points_history)
        
        # Calculate build cost based on biome
        biome = self.biome_classifier.classify(point_data)
        biome_props = self.biome_classifier.get_biome_properties(biome)
        
        base_costs = {
            LocationType.CAMP: 5.0,
            LocationType.HOUSE: 15.0,
            LocationType.TOWER: 20.0,
            LocationType.LIBRARY: 25.0
        }
        
        base_cost = base_costs.get(location_type, 10.0)
        build_cost = base_cost * biome_props["build_cost"]
        
        location = Location(location_type, point_id, name, build_cost)
        self.locations[point_id] = location
        
        logger.info("biomes.location_built", extra={
            "type": location_type.value,
            "point_id": point_id,
            "name": name,
            "biome": biome.value,
            "cost": build_cost
        })
        
        return location
    
    def get_location(self, point_id: str) -> Optional[Location]:
        """Get location at point."""
        return self.locations.get(point_id)
    
    def get_nearby_locations(self, point_data: Dict, 
                            all_points: List[Dict], 
                            radius: float = 5.0) -> List[Location]:
        """Get locations within radius.
        
        Args:
            point_data: Current point
            all_points: All points with locations
            radius: Search radius
            
        Returns:
            List of nearby locations
        """
        x, y = point_data['x'], point_data['y']
        nearby = []
        
        for p in all_points:
            if p.get('point_id') not in self.locations:
                continue
            
            px, py = p['x'], p['y']
            dist = np.sqrt((px - x)**2 + (py - y)**2)
            
            if dist <= radius:
                nearby.append(self.locations[p['point_id']])
        
        return nearby
