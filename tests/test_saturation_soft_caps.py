"""Tests for Saturation & Soft Caps (T-P2-021)."""
import pytest
import math
from src.core.core import OntogenSystem


class TestSoftCapMechanism:
    """Test suite for _apply_soft_cap() method."""

    def test_soft_cap_below_threshold(self, monkeypatch):
        """Values below cap pass through unchanged."""
        monkeypatch.setenv('ONT_MEMORY_STORE', '0')
        monkeypatch.setenv('USE_MOCK_BACKEND', '1')
        sys = OntogenSystem()
        
        result = sys._apply_soft_cap(0.8, 0.95)
        
        assert result == 0.8

    def test_soft_cap_at_threshold(self, monkeypatch):
        """Value exactly at cap passes through."""
        monkeypatch.setenv('ONT_MEMORY_STORE', '0')
        monkeypatch.setenv('USE_MOCK_BACKEND', '1')
        sys = OntogenSystem()
        
        result = sys._apply_soft_cap(0.95, 0.95)
        
        assert result == 0.95

    def test_soft_cap_above_threshold(self, monkeypatch):
        """Values above cap are softly limited via tanh."""
        monkeypatch.setenv('ONT_MEMORY_STORE', '0')
        monkeypatch.setenv('USE_MOCK_BACKEND', '1')
        sys = OntogenSystem()
        
        result = sys._apply_soft_cap(1.2, 0.95)
        
        # Should be > 0.95 but < 1.2 (soft compression)
        assert 0.95 < result < 1.2
        # Should be < 1.0 (asymptotic limit)
        assert result < 1.0

    def test_soft_cap_extreme_overshoot(self, monkeypatch):
        """Extreme overshoot is compressed to near 1.0."""
        monkeypatch.setenv('ONT_MEMORY_STORE', '0')
        monkeypatch.setenv('USE_MOCK_BACKEND', '1')
        sys = OntogenSystem()
        
        result = sys._apply_soft_cap(5.0, 0.95)
        
        # tanh asymptote: should be very close to 1.0 (can equal 1.0 for extreme values)
        assert result <= 1.0
        assert result > 0.99

    def test_soft_cap_disabled_when_cap_invalid(self, monkeypatch):
        """Soft cap disabled when cap <= 0 or >= 1."""
        monkeypatch.setenv('ONT_MEMORY_STORE', '0')
        monkeypatch.setenv('USE_MOCK_BACKEND', '1')
        sys = OntogenSystem()
        
        # cap = 0 (disabled)
        assert sys._apply_soft_cap(1.5, 0.0) == 1.5
        # cap = 1.0 (disabled)
        assert sys._apply_soft_cap(1.5, 1.0) == 1.5
        # cap > 1.0 (disabled)
        assert sys._apply_soft_cap(1.5, 1.1) == 1.5


class TestOvershootStability:
    """Test overshoot stability in dynamics."""

    def test_trust_overshoot_stability(self, monkeypatch):
        """Trust overshoot is stabilized by soft cap."""
        monkeypatch.setenv('ONT_MEMORY_STORE', '0')
        monkeypatch.setenv('ONT_MULTILAYER_DECAY_ENABLE', '1')
        monkeypatch.setenv('ONT_TRUST_SAT_CAP', '0.95')
        monkeypatch.setenv('USE_MOCK_BACKEND', '1')
        
        sys = OntogenSystem()
        # Force extreme trust_fast
        sys.internal_state['trust_fast'] = 1.5
        sys.internal_state['trust_slow'] = 0.9
        before = dict(sys.internal_state)
        
        sys._apply_dynamics(0.0, 0.0, before)
        
        # Final trust should be < 1.0 due to soft cap
        assert sys.internal_state['trust'] < 1.0

    def test_valence_overshoot_stability(self, monkeypatch):
        """Valence overshoot is stabilized by soft cap."""
        monkeypatch.setenv('ONT_MEMORY_STORE', '0')
        monkeypatch.setenv('ONT_MULTILAYER_DECAY_ENABLE', '1')
        monkeypatch.setenv('ONT_VALENCE_SAT_CAP', '0.95')
        monkeypatch.setenv('USE_MOCK_BACKEND', '1')
        
        sys = OntogenSystem()
        sys.internal_state['valence_fast'] = 1.8
        sys.internal_state['valence_slow'] = 0.85
        before = dict(sys.internal_state)
        
        sys._apply_dynamics(0.0, 0.0, before)
        
        assert sys.internal_state['valence'] < 1.0

    def test_soft_cap_preserves_ordering(self, monkeypatch):
        """Soft cap preserves relative ordering of values."""
        monkeypatch.setenv('ONT_MEMORY_STORE', '0')
        monkeypatch.setenv('USE_MOCK_BACKEND', '1')
        sys = OntogenSystem()
        
        v1 = sys._apply_soft_cap(1.0, 0.95)
        v2 = sys._apply_soft_cap(1.1, 0.95)
        v3 = sys._apply_soft_cap(1.2, 0.95)
        
        # Ordering preserved
        assert v1 < v2 < v3

    def test_soft_cap_continuous(self, monkeypatch):
        """Soft cap is continuous at threshold."""
        monkeypatch.setenv('ONT_MEMORY_STORE', '0')
        monkeypatch.setenv('USE_MOCK_BACKEND', '1')
        sys = OntogenSystem()
        cap = 0.95
        
        # Values just below and above cap
        below = sys._apply_soft_cap(cap - 0.001, cap)
        at = sys._apply_soft_cap(cap, cap)
        above = sys._apply_soft_cap(cap + 0.001, cap)
        
        # Should be continuous (no jump)
        assert abs(below - at) < 0.01
        assert abs(above - at) < 0.01
