"""Integration tests for Phase 5 components with OntogenSystem (T-P5-057)"""
import pytest
import os


def test_phase5_components_initialization():
    """Проверяет что Phase 5 компоненты инициализируются при включении флагов."""
    # Enable all Phase 5 components
    os.environ['ONT_REALITY_MANAGER_ENABLE'] = '1'
    os.environ['ONT_SMOOTH_WINDOW_ENABLE'] = '1'
    os.environ['ONT_CLIMATE_GENERATOR_ENABLE'] = '1'
    os.environ['ONT_INTERNAL_WORLD_ENABLE'] = '1'
    
    try:
        from src.core.core import OntogenSystem
        system = OntogenSystem()
        
        # Verify components are initialized
        assert hasattr(system, 'reality_manager')
        assert system.reality_manager is not None
        
        assert hasattr(system, 'smooth_window_manager')
        assert system.smooth_window_manager is not None
        
        assert hasattr(system, 'climate_generator')
        assert system.climate_generator is not None
        
    finally:
        # Cleanup
        del os.environ['ONT_REALITY_MANAGER_ENABLE']
        del os.environ['ONT_SMOOTH_WINDOW_ENABLE']
        del os.environ['ONT_CLIMATE_GENERATOR_ENABLE']
        del os.environ['ONT_INTERNAL_WORLD_ENABLE']


def test_phase5_components_disabled_by_default():
    """Проверяет что Phase 5 компоненты отключены по умолчанию."""
    # Explicitly disable flags
    os.environ['ONT_REALITY_MANAGER_ENABLE'] = '0'
    os.environ['ONT_SMOOTH_WINDOW_ENABLE'] = '0'
    os.environ['ONT_CLIMATE_GENERATOR_ENABLE'] = '0'
    
    try:
        # Force reload config to pick up new env vars
        import importlib
        import config
        importlib.reload(config)
        
        from src.core.core import OntogenSystem
        system = OntogenSystem()
        
        # Verify components are None when disabled
        assert hasattr(system, 'reality_manager')
        assert system.reality_manager is None
        
        assert hasattr(system, 'smooth_window_manager')
        assert system.smooth_window_manager is None
        
        assert hasattr(system, 'climate_generator')
        assert system.climate_generator is None
    finally:
        # Cleanup
        del os.environ['ONT_REALITY_MANAGER_ENABLE']
        del os.environ['ONT_SMOOTH_WINDOW_ENABLE']
        del os.environ['ONT_CLIMATE_GENERATOR_ENABLE']
