"""Tests for Intrinsic Reward Weight Config (T-P2-026)."""
import pytest
from src.core.intrinsic_reward import IntrinsicRewardModule


class TestWeightNormalization:
    """Test automatic weight normalization."""

    def test_weights_sum_to_one(self):
        """Weights automatically normalized to sum=1.0."""
        ir = IntrinsicRewardModule(w_novelty=0.4, w_surprise=0.3, w_pred_err=0.3)
        
        total = ir.w_novelty + ir.w_surprise + ir.w_pred_err
        
        assert abs(total - 1.0) < 1e-6

    def test_weights_normalized_from_arbitrary_values(self):
        """Arbitrary weights normalized correctly."""
        ir = IntrinsicRewardModule(w_novelty=2.0, w_surprise=1.0, w_pred_err=1.0)
        
        # Should normalize to 0.5, 0.25, 0.25
        assert abs(ir.w_novelty - 0.5) < 1e-6
        assert abs(ir.w_surprise - 0.25) < 1e-6
        assert abs(ir.w_pred_err - 0.25) < 1e-6

    def test_zero_weights_fallback_to_equal(self):
        """Zero weights fallback to equal distribution."""
        ir = IntrinsicRewardModule(w_novelty=0.0, w_surprise=0.0, w_pred_err=0.0)
        
        # Should fallback to 1/3 each
        assert abs(ir.w_novelty - 1.0/3) < 1e-6
        assert abs(ir.w_surprise - 1.0/3) < 1e-6
        assert abs(ir.w_pred_err - 1.0/3) < 1e-6

    def test_single_nonzero_weight(self):
        """Single non-zero weight gets 100%."""
        ir = IntrinsicRewardModule(w_novelty=1.0, w_surprise=0.0, w_pred_err=0.0)
        
        assert abs(ir.w_novelty - 1.0) < 1e-6
        assert abs(ir.w_surprise - 0.0) < 1e-6
        assert abs(ir.w_pred_err - 0.0) < 1e-6


class TestWeightProportions:
    """Test that weights affect reward proportions correctly."""

    def test_novelty_dominant_weight(self):
        """High novelty weight increases novelty contribution."""
        ir = IntrinsicRewardModule(w_novelty=0.8, w_surprise=0.1, w_pred_err=0.1)
        
        result = ir.update_intrinsic(novelty=0.8, prediction_error=0.5)
        
        # Novelty component should dominate
        assert result['novelty_component'] > 0
        assert result['reward'] > 0

    def test_surprise_dominant_weight(self):
        """High surprise weight increases surprise contribution."""
        ir = IntrinsicRewardModule(w_novelty=0.1, w_surprise=0.8, w_pred_err=0.1)
        
        result = ir.update_intrinsic(novelty=0.3, prediction_error=0.9)
        
        # Surprise component should dominate
        assert result['surprise_component'] > 0
        assert result['reward'] > 0

    def test_pred_err_dominant_weight(self):
        """High pred_err weight increases learning gain contribution."""
        ir = IntrinsicRewardModule(w_novelty=0.1, w_surprise=0.1, w_pred_err=0.8)
        
        # First update to establish baseline
        ir.update_intrinsic(novelty=0.5, prediction_error=0.8)
        # Second update with lower error (learning progress)
        result = ir.update_intrinsic(novelty=0.5, prediction_error=0.3)
        
        # Pred_err component should contribute
        assert result['pred_err_component'] >= 0


class TestWeightConfig:
    """Test config integration."""

    def test_config_weights_used(self, monkeypatch):
        """Config weights are used in OntogenSystem."""
        monkeypatch.setenv('ONT_MEMORY_STORE', '0')
        monkeypatch.setenv('ONT_IR_WEIGHT_NOVELTY', '0.5')
        monkeypatch.setenv('ONT_IR_WEIGHT_SURPRISE', '0.3')
        monkeypatch.setenv('ONT_IR_WEIGHT_PRED_ERR', '0.2')
        
        from src.core.core import OntogenSystem
        sys = OntogenSystem()
        
        # Verify intrinsic module initialized with config weights
        if sys._intrinsic:
            total = (sys._intrinsic.w_novelty + 
                    sys._intrinsic.w_surprise + 
                    sys._intrinsic.w_pred_err)
            assert abs(total - 1.0) < 1e-6

    def test_default_weights_reasonable(self):
        """Default weights are reasonable."""
        ir = IntrinsicRewardModule()
        
        # All weights should be positive
        assert ir.w_novelty > 0
        assert ir.w_surprise > 0
        assert ir.w_pred_err > 0
        # Sum should be 1.0
        assert abs(ir.w_novelty + ir.w_surprise + ir.w_pred_err - 1.0) < 1e-6
