"""Tests for Biomes & Locations (T-P4-052)"""
import pytest
from src.core.biomes import BiomeClassifier, BiomeType, LocationManager, LocationType


def test_classify_mountains():
    """Test mountain biome classification."""
    classifier = BiomeClassifier()
    point = {'x': 0, 'y': 0, 'z': 0.8, 'accessibility': 1.0}
    biome = classifier.classify(point)
    assert biome == BiomeType.MOUNTAINS


def test_classify_ocean():
    """Test ocean biome classification."""
    classifier = BiomeClassifier()
    point = {'x': 0, 'y': 0, 'z': -0.5, 'accessibility': 0.2}
    biome = classifier.classify(point)
    assert biome == BiomeType.OCEAN


def test_classify_desert():
    """Test desert biome classification."""
    classifier = BiomeClassifier()
    point = {'x': 0, 'y': 0, 'z': 0.0, 'accessibility': 0.2}
    biome = classifier.classify(point)
    assert biome == BiomeType.DESERT


def test_classify_forest():
    """Test emergent biome classification."""
    classifier = BiomeClassifier()
    # Calibrate with diverse data
    points = [
        {'z': -0.5, 'accessibility': 0.3},
        {'z': 0.0, 'accessibility': 0.5},
        {'z': 0.2, 'accessibility': 0.8},
        {'z': 0.8, 'accessibility': 0.9}
    ]
    classifier.calibrate(points)
    
    # High accessibility point should not be desert/ocean
    point = {'x': 0, 'y': 0, 'z': 0.2, 'accessibility': 0.8}
    biome = classifier.classify(point)
    assert biome not in [BiomeType.DESERT, BiomeType.OCEAN]


def test_classify_plains():
    """Test plains biome classification."""
    classifier = BiomeClassifier()
    point = {'x': 0, 'y': 0, 'z': 0.0, 'accessibility': 0.8}
    biome = classifier.classify(point)
    assert biome == BiomeType.PLAINS


def test_biome_properties():
    """Test biome properties."""
    classifier = BiomeClassifier()
    props = classifier.get_biome_properties(BiomeType.MOUNTAINS)
    assert 'movement_cost' in props
    assert 'build_cost' in props
    assert props['movement_cost'] > 1.0


def test_build_location():
    """Test building location."""
    manager = LocationManager()
    point_data = {'x': 0, 'y': 0, 'z': 0.0, 'accessibility': 1.0}
    location = manager.build_location(LocationType.CAMP, "p1", point_data, "Base Camp")
    
    assert location is not None
    assert location.location_type == LocationType.CAMP
    assert location.name == "Base Camp"


def test_build_location_duplicate():
    """Test duplicate location prevention."""
    manager = LocationManager()
    point_data = {'x': 0, 'y': 0, 'z': 0.0, 'accessibility': 1.0}
    
    manager.build_location(LocationType.CAMP, "p1", point_data, "Camp 1")
    location2 = manager.build_location(LocationType.HOUSE, "p1", point_data, "House 1")
    
    assert location2 is None


def test_location_benefits():
    """Test location benefits."""
    manager = LocationManager()
    point_data = {'x': 0, 'y': 0, 'z': 0.0, 'accessibility': 1.0}
    location = manager.build_location(LocationType.LIBRARY, "p1", point_data, "Library")
    
    benefits = location.get_benefits()
    assert 'memory_retention' in benefits


def test_get_nearby_locations():
    """Test finding nearby locations."""
    manager = LocationManager()
    
    # Build locations
    p1 = {'x': 0, 'y': 0, 'z': 0, 'accessibility': 1.0, 'point_id': 'p1'}
    p2 = {'x': 2, 'y': 0, 'z': 0, 'accessibility': 1.0, 'point_id': 'p2'}
    p3 = {'x': 10, 'y': 0, 'z': 0, 'accessibility': 1.0, 'point_id': 'p3'}
    
    manager.build_location(LocationType.CAMP, "p1", p1, "Camp 1")
    manager.build_location(LocationType.HOUSE, "p2", p2, "House 1")
    manager.build_location(LocationType.TOWER, "p3", p3, "Tower 1")
    
    # Find nearby from p1
    nearby = manager.get_nearby_locations(p1, [p1, p2, p3], radius=5.0)
    
    assert len(nearby) == 2  # p1 and p2, not p3
