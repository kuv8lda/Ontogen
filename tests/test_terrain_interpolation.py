"""Tests for Terrain Interpolation (T-P4-049b)"""
import pytest
import numpy as np
from src.core.terrain_interpolation import TerrainInterpolator, create_terrain_grid


def test_linear_interpolation():
    """Test linear interpolation baseline."""
    points = [(0, 0, 0), (1, 0, 1), (0, 1, 1), (1, 1, 0)]
    grid_x, grid_y = np.meshgrid([0.5], [0.5])
    
    interp = TerrainInterpolator(method="linear")
    z = interp.interpolate(points, grid_x, grid_y)
    
    assert z.shape == (1, 1)
    assert 0 <= z[0, 0] <= 1


def test_cubic_interpolation():
    """Test cubic spline interpolation."""
    points = [(0, 0, 0), (1, 0, 1), (0, 1, 1), (1, 1, 0)]
    grid_x, grid_y = np.meshgrid([0.5], [0.5])
    
    interp = TerrainInterpolator(method="cubic")
    z = interp.interpolate(points, grid_x, grid_y)
    
    assert z.shape == (1, 1)


def test_rbf_interpolation():
    """Test RBF (kriging-like) interpolation."""
    points = [(0, 0, 0), (1, 0, 1), (0, 1, 1), (1, 1, 0)]
    grid_x, grid_y = np.meshgrid([0.5], [0.5])
    
    interp = TerrainInterpolator(method="rbf")
    z = interp.interpolate(points, grid_x, grid_y)
    
    assert z.shape == (1, 1)


def test_insufficient_points():
    """Test handling of insufficient points."""
    points = [(0, 0, 0), (1, 0, 1)]
    grid_x, grid_y = np.meshgrid([0.5], [0.5])
    
    interp = TerrainInterpolator(method="linear")
    z = interp.interpolate(points, grid_x, grid_y)
    
    assert np.all(z == 0)


def test_create_terrain_grid():
    """Test terrain grid creation."""
    points = [(0, 0, 0), (1, 0, 1), (0, 1, 1), (1, 1, 0)]
    
    grid_x, grid_y, grid_z = create_terrain_grid(points, resolution=10, method="linear")
    
    assert grid_x.shape == (10, 10)
    assert grid_y.shape == (10, 10)
    assert grid_z.shape == (10, 10)


def test_invalid_method_fallback():
    """Test fallback to linear for invalid method."""
    interp = TerrainInterpolator(method="invalid")
    assert interp.method == "linear"
