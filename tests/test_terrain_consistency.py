"""Tests for Terrain Consistency (T-P4-050)"""
import pytest
import numpy as np
from src.core.terrain_consistency import TerrainValidator, detect_contradictions


def test_gradient_validation_pass():
    """Test gradient validation with valid terrain."""
    points = [(0, 0, 0), (1, 0, 0.3), (2, 0, 0.5)]
    validator = TerrainValidator(max_gradient=0.5)
    result = validator.validate_gradients(points)
    assert result['valid']
    assert len(result['violations']) == 0


def test_gradient_validation_fail():
    """Test gradient validation with cliff."""
    points = [(0, 0, 0), (1, 0, 1.0)]  # gradient = 1.0
    validator = TerrainValidator(max_gradient=0.5)
    result = validator.validate_gradients(points)
    assert not result['valid']
    assert len(result['violations']) == 1
    assert result['violations'][0]['gradient'] == 1.0


def test_semantic_coherence_pass():
    """Test semantic coherence with consistent heights."""
    emb1 = np.array([1.0, 0.0, 0.0])
    emb2 = np.array([0.9, 0.1, 0.0])  # Similar
    points = [(0, 0, 0.5, emb1), (1, 0, 0.6, emb2)]
    validator = TerrainValidator(semantic_threshold=0.8)
    result = validator.validate_semantic_coherence(points)
    assert result['valid']


def test_semantic_coherence_fail():
    """Test semantic coherence with inconsistent heights."""
    emb1 = np.array([1.0, 0.0, 0.0])
    emb2 = np.array([0.95, 0.05, 0.0])  # Very similar
    points = [(0, 0, 0.0, emb1), (1, 0, 1.0, emb2)]  # Large height diff
    validator = TerrainValidator(semantic_threshold=0.8)
    result = validator.validate_semantic_coherence(points)
    assert not result['valid']
    assert len(result['violations']) > 0


def test_accessibility_validation_pass():
    """Test accessibility validation with isolated low-access point."""
    points = [(0, 0, 0.5, 1.0), (10, 10, 0.5, 0.2)]  # Far apart
    validator = TerrainValidator()
    result = validator.validate_accessibility(points)
    assert result['valid']


def test_accessibility_validation_fail():
    """Test accessibility validation with clustered low-access point."""
    points = [(0, 0, 0.5, 1.0), (1, 0, 0.5, 0.2)]  # Close together
    validator = TerrainValidator()
    result = validator.validate_accessibility(points)
    assert not result['valid']


def test_validate_all():
    """Test combined validation."""
    points_data = [
        {'x': 0, 'y': 0, 'z': 0, 'embedding': np.array([1, 0, 0]), 'accessibility': 1.0},
        {'x': 1, 'y': 0, 'z': 0.3, 'embedding': np.array([0.9, 0.1, 0]), 'accessibility': 1.0}
    ]
    validator = TerrainValidator()
    result = validator.validate_all(points_data)
    assert result['valid']
    assert result['total_violations'] == 0


def test_detect_contradictions():
    """Test convenience function."""
    points_data = [
        {'x': 0, 'y': 0, 'z': 0},
        {'x': 1, 'y': 0, 'z': 1.0}  # Steep gradient
    ]
    violations = detect_contradictions(points_data, max_gradient=0.5)
    assert len(violations) > 0
    assert violations[0]['type'] == 'gradient'
