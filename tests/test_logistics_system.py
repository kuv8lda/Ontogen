"""Tests for Logistics System (T-P4-051)"""
import pytest
from src.core.logistics_system import LogisticsCalculator, MovementType, Infrastructure


def test_trail_cost_flat():
    """Test trail cost on flat terrain."""
    calc = LogisticsCalculator()
    cost = calc.calculate_cost((0, 0, 0), (10, 0, 0), MovementType.TRAIL)
    assert cost == 10.0  # base_cost * distance


def test_trail_cost_steep():
    """Test trail cost on steep terrain."""
    calc = LogisticsCalculator()
    cost = calc.calculate_cost((0, 0, 0), (10, 0, 5), MovementType.TRAIL)
    assert cost > 10.0  # Steeper = more expensive


def test_zipline_downhill():
    """Test zipline works downhill."""
    calc = LogisticsCalculator()
    cost = calc.calculate_cost((0, 0, 10), (10, 0, 0), MovementType.ZIPLINE)
    assert cost < float('inf')


def test_zipline_uphill_impossible():
    """Test zipline doesn't work uphill."""
    calc = LogisticsCalculator()
    cost = calc.calculate_cost((0, 0, 0), (10, 0, 10), MovementType.ZIPLINE)
    assert cost == float('inf')


def test_airplane_ignores_terrain():
    """Test airplane has fixed cost regardless of terrain."""
    calc = LogisticsCalculator()
    cost1 = calc.calculate_cost((0, 0, 0), (10, 0, 0), MovementType.AIRPLANE)
    cost2 = calc.calculate_cost((0, 0, 0), (10, 0, 10), MovementType.AIRPLANE)
    assert abs(cost1 - cost2) < 1.0  # Similar costs


def test_find_best_route():
    """Test finding cheapest route."""
    calc = LogisticsCalculator()
    types = [MovementType.TRAIL, MovementType.AIRPLANE]
    best_type, cost = calc.find_best_route((0, 0, 0), (10, 0, 0), types)
    assert best_type == MovementType.TRAIL  # Cheaper for short distance


def test_build_road():
    """Test road construction."""
    infra = Infrastructure()
    assert infra.build_road("p1", "p2")
    assert infra.has_road("p1", "p2")
    assert infra.has_road("p2", "p1")  # Bidirectional


def test_build_road_duplicate():
    """Test duplicate road prevention."""
    infra = Infrastructure()
    assert infra.build_road("p1", "p2")
    assert not infra.build_road("p1", "p2")


def test_build_zipline_directional():
    """Test zipline is directional."""
    infra = Infrastructure()
    assert infra.build_zipline("p1", "p2")
    assert infra.has_zipline("p1", "p2")
    assert not infra.has_zipline("p2", "p1")


def test_get_available_types():
    """Test getting available movement types."""
    infra = Infrastructure()
    types = infra.get_available_types("p1", "p2")
    assert MovementType.TRAIL in types
    assert MovementType.AIRPLANE in types
    
    infra.build_road("p1", "p2")
    types = infra.get_available_types("p1", "p2")
    assert MovementType.ROAD in types
