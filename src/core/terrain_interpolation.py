"""Terrain Interpolation for Internal World (T-P4-049b)

Provides interpolation methods for semantic terrain:
- Linear (baseline)
- Cubic spline (smooth)
- Kriging (advanced, optional)
"""
import logging
from typing import List, Tuple, Optional
import numpy as np
from scipy.interpolate import griddata, RBFInterpolator

logger = logging.getLogger(__name__)


class TerrainInterpolator:
    """Interpolates terrain height (z-coordinate) from sparse memory points."""
    
    def __init__(self, method: str = "linear"):
        """Initialize interpolator.
        
        Args:
            method: Interpolation method ('linear', 'cubic', 'rbf')
        """
        self.method = method
        self._validate_method()
    
    def _validate_method(self):
        """Validate interpolation method."""
        valid = ["linear", "cubic", "rbf"]
        if self.method not in valid:
            logger.warning(f"terrain_interpolation.invalid_method: {self.method}, using linear")
            self.method = "linear"
    
    def interpolate(self, points: List[Tuple[float, float, float]], 
                   grid_x: np.ndarray, grid_y: np.ndarray) -> np.ndarray:
        """Interpolate terrain height on grid.
        
        Args:
            points: List of (x, y, z) tuples from memory points
            grid_x: X coordinates of grid (2D array)
            grid_y: Y coordinates of grid (2D array)
            
        Returns:
            Interpolated z values on grid (2D array)
        """
        if len(points) < 3:
            logger.warning("terrain_interpolation.insufficient_points")
            return np.zeros_like(grid_x)
        
        xy = np.array([(p[0], p[1]) for p in points])
        z = np.array([p[2] for p in points])
        
        grid_points = np.column_stack([grid_x.ravel(), grid_y.ravel()])
        
        try:
            if self.method == "rbf":
                z_interp = self._interpolate_rbf(xy, z, grid_points)
            else:
                z_interp = griddata(xy, z, grid_points, method=self.method, fill_value=0.0)
            
            return z_interp.reshape(grid_x.shape)
        except Exception as e:
            logger.error(f"terrain_interpolation.error: {e}")
            return np.zeros_like(grid_x)
    
    def _interpolate_rbf(self, xy: np.ndarray, z: np.ndarray, 
                        grid_points: np.ndarray) -> np.ndarray:
        """RBF interpolation (smooth, kriging-like)."""
        rbf = RBFInterpolator(xy, z, kernel="thin_plate_spline", smoothing=0.1)
        return rbf(grid_points)


def create_terrain_grid(points: List[Tuple[float, float, float]], 
                       resolution: int = 50, 
                       method: str = "linear") -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Create interpolated terrain grid from memory points.
    
    Args:
        points: List of (x, y, z) tuples
        resolution: Grid resolution (NxN)
        method: Interpolation method
        
    Returns:
        (grid_x, grid_y, grid_z) tuple of 2D arrays
    """
    if len(points) < 3:
        return np.array([]), np.array([]), np.array([])
    
    x_coords = [p[0] for p in points]
    y_coords = [p[1] for p in points]
    
    x_min, x_max = min(x_coords), max(x_coords)
    y_min, y_max = min(y_coords), max(y_coords)
    
    # Add padding
    x_range = x_max - x_min
    y_range = y_max - y_min
    padding = 0.1
    
    x_min -= x_range * padding
    x_max += x_range * padding
    y_min -= y_range * padding
    y_max += y_range * padding
    
    grid_x, grid_y = np.meshgrid(
        np.linspace(x_min, x_max, resolution),
        np.linspace(y_min, y_max, resolution)
    )
    
    interpolator = TerrainInterpolator(method)
    grid_z = interpolator.interpolate(points, grid_x, grid_y)
    
    logger.info("terrain_interpolation.grid_created", extra={
        "resolution": resolution,
        "method": method,
        "num_points": len(points)
    })
    
    return grid_x, grid_y, grid_z
