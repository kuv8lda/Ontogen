"""Tests for Mapping V1 vs V2 Baseline (T-P2-023)."""
import pytest
from src.core.genparam_utils import map_state_v1, map_state_v2, adjust_generation_params


class TestMappingV1V2Comparison:
    """Compare V1 (linear) vs V2 (non-linear) mappings."""

    def test_v1_linear_temperature(self):
        """V1 applies linear temperature adjustment."""
        base = {'temperature': 0.7}
        state = {'arousal': 0.8, 'curiosity': 0.5, 'valence': 0.5}
        
        result = map_state_v1(base, state)
        
        # arousal 0.8 -> delta = (0.8 - 0.3) * 0.5 = 0.25
        assert abs(result['temperature'] - 0.95) < 0.01

    def test_v2_nonlinear_temperature(self):
        """V2 applies non-linear temperature adjustment."""
        base = {'temperature': 0.7}
        state = {'arousal': 0.8, 'curiosity': 0.5, 'valence': 0.5, 'mood': 0.5, 'trust': 0.5}
        
        result = map_state_v2(base, state)
        
        # Should have multiple effects combined
        assert result['temperature'] != base['temperature']

    def test_v1_v2_different_outputs(self):
        """V1 and V2 produce different results for same input."""
        base = {'temperature': 0.7, 'top_p': 0.9}
        state = {'arousal': 0.8, 'curiosity': 0.7, 'valence': 0.6, 'mood': 0.6, 'trust': 0.7}
        
        v1 = map_state_v1(base, state)
        v2 = map_state_v2(base, state)
        
        # Should differ (V2 has more factors)
        assert v1['temperature'] != v2['temperature']

    def test_v1_empty_state(self):
        """V1 returns base params for empty state."""
        base = {'temperature': 0.7}
        
        result = map_state_v1(base, {})
        
        assert result == base

    def test_v2_empty_state(self):
        """V2 returns base params for empty state."""
        base = {'temperature': 0.7}
        
        result = map_state_v2(base, {})
        
        assert result == base


class TestMappingStatisticalReport:
    """Test statistical comparison of V1 vs V2."""

    def test_v1_v2_delta_temperature(self):
        """Measure delta between V1 and V2 temperature."""
        base = {'temperature': 0.7}
        states = [
            {'arousal': 0.3, 'curiosity': 0.5, 'valence': 0.5, 'mood': 0.5, 'trust': 0.5},
            {'arousal': 0.8, 'curiosity': 0.8, 'valence': 0.8, 'mood': 0.8, 'trust': 0.8},
            {'arousal': 0.1, 'curiosity': 0.2, 'valence': 0.2, 'mood': 0.2, 'trust': 0.2},
        ]
        
        deltas = []
        for state in states:
            v1 = map_state_v1(base, state)
            v2 = map_state_v2(base, state)
            delta = abs(v1['temperature'] - v2['temperature'])
            deltas.append(delta)
        
        # V1 and V2 should differ (non-zero deltas)
        assert any(d > 0.01 for d in deltas)

    def test_v1_v2_delta_top_p(self):
        """Measure delta between V1 and V2 top_p."""
        base = {'top_p': 0.9}
        state = {'arousal': 0.7, 'curiosity': 0.8, 'valence': 0.6, 'mood': 0.6, 'trust': 0.6}
        
        v1 = map_state_v1(base, state)
        v2 = map_state_v2(base, state)
        
        # V1 adjusts top_p, V2 might not (depends on implementation)
        assert 'top_p' in v1
        assert 'top_p' in v2

    def test_statistical_report_100_states(self):
        """Generate statistical report over 100 random states."""
        import random
        random.seed(42)
        
        base = {'temperature': 0.7, 'top_p': 0.9, 'top_k': 50}
        deltas_temp = []
        deltas_top_p = []
        deltas_top_k = []
        
        for _ in range(100):
            state = {
                'arousal': random.uniform(0.0, 1.0),
                'curiosity': random.uniform(0.0, 1.0),
                'valence': random.uniform(0.0, 1.0),
                'mood': random.uniform(0.0, 1.0),
                'trust': random.uniform(0.0, 1.0),
            }
            v1 = map_state_v1(base, state)
            v2 = map_state_v2(base, state)
            
            deltas_temp.append(abs(v1['temperature'] - v2['temperature']))
            deltas_top_p.append(abs(v1.get('top_p', base['top_p']) - v2.get('top_p', base['top_p'])))
            deltas_top_k.append(abs(v1.get('top_k', base['top_k']) - v2.get('top_k', base['top_k'])))
        
        # Statistical assertions
        avg_temp_delta = sum(deltas_temp) / len(deltas_temp)
        max_temp_delta = max(deltas_temp)
        
        # V1 and V2 should differ on average
        assert avg_temp_delta > 0.1, f"Average temp delta too small: {avg_temp_delta}"
        # Max delta should be within acceptable bounds (not extreme)
        assert max_temp_delta < 3.0, f"Max temp delta too large: {max_temp_delta}"

    def test_delta_boundaries_documented(self):
        """Verify deltas stay within documented acceptable boundaries."""
        base = {'temperature': 0.7, 'top_p': 0.9}
        
        # Extreme states
        extreme_states = [
            {'arousal': 0.0, 'curiosity': 0.0, 'valence': 0.0, 'mood': 0.0, 'trust': 0.0},
            {'arousal': 1.0, 'curiosity': 1.0, 'valence': 1.0, 'mood': 1.0, 'trust': 1.0},
        ]
        
        for state in extreme_states:
            v1 = map_state_v1(base, state)
            v2 = map_state_v2(base, state)
            
            temp_delta = abs(v1['temperature'] - v2['temperature'])
            # Documented acceptable boundary: temperature delta < 2.0
            assert temp_delta < 2.0, f"Temperature delta {temp_delta} exceeds boundary"

    def test_generate_statistical_report(self):
        """Generate comprehensive statistical report for V1 vs V2."""
        import random
        random.seed(42)
        
        base = {'temperature': 0.7, 'top_p': 0.9, 'top_k': 50}
        report = self._generate_statistical_report(base, n_samples=100)
        
        # Verify report structure
        assert 'n_samples' in report
        assert 'temperature' in report
        assert 'top_p' in report
        assert report['n_samples'] == 100
        
        # Verify temperature stats
        temp_stats = report['temperature']
        assert 'mean_delta' in temp_stats
        assert 'max_delta' in temp_stats
        assert 'min_delta' in temp_stats
        assert 'std_delta' in temp_stats
        
        # Sanity checks
        assert temp_stats['mean_delta'] > 0.0
        assert temp_stats['max_delta'] >= temp_stats['mean_delta']
        assert temp_stats['min_delta'] <= temp_stats['mean_delta']

    def _generate_statistical_report(self, base_params, n_samples=100):
        """Generate statistical report comparing V1 and V2 mappings."""
        import random
        
        deltas_temp = []
        deltas_top_p = []
        deltas_top_k = []
        
        for _ in range(n_samples):
            state = {
                'arousal': random.uniform(0.0, 1.0),
                'curiosity': random.uniform(0.0, 1.0),
                'valence': random.uniform(0.0, 1.0),
                'mood': random.uniform(0.0, 1.0),
                'trust': random.uniform(0.0, 1.0),
            }
            v1 = map_state_v1(base_params, state)
            v2 = map_state_v2(base_params, state)
            
            deltas_temp.append(abs(v1['temperature'] - v2['temperature']))
            deltas_top_p.append(abs(v1.get('top_p', base_params.get('top_p', 0.9)) - 
                                   v2.get('top_p', base_params.get('top_p', 0.9))))
            deltas_top_k.append(abs(v1.get('top_k', base_params.get('top_k', 50)) - 
                                   v2.get('top_k', base_params.get('top_k', 50))))
        
        def stats(deltas):
            import math
            mean = sum(deltas) / len(deltas)
            variance = sum((d - mean) ** 2 for d in deltas) / len(deltas)
            return {
                'mean_delta': mean,
                'max_delta': max(deltas),
                'min_delta': min(deltas),
                'std_delta': math.sqrt(variance),
            }
        
        return {
            'n_samples': n_samples,
            'temperature': stats(deltas_temp),
            'top_p': stats(deltas_top_p),
            'top_k': stats(deltas_top_k),
        }


class TestAdjustGenerationParamsDispatch:
    """Test dispatch logic based on ONT_GEN_MAPPING_V2 flag."""

    def test_dispatch_uses_v1_when_flag_off(self, monkeypatch):
        """adjust_generation_params uses V1 when flag=0."""
        monkeypatch.setattr('src.core.genparam_utils._cfg.ONT_GEN_MAPPING_V2', False)
        
        base = {'temperature': 0.7}
        state = {'arousal': 0.8, 'curiosity': 0.5, 'valence': 0.5}
        
        result = adjust_generation_params(base, state)
        v1_result = map_state_v1(base, state)
        
        assert result['temperature'] == v1_result['temperature']

    def test_dispatch_uses_v2_when_flag_on(self, monkeypatch):
        """adjust_generation_params uses V2 when flag=1."""
        monkeypatch.setattr('src.core.genparam_utils._cfg.ONT_GEN_MAPPING_V2', True)
        
        base = {'temperature': 0.7}
        state = {'arousal': 0.8, 'curiosity': 0.5, 'valence': 0.5, 'mood': 0.5, 'trust': 0.5}
        
        result = adjust_generation_params(base, state)
        v2_result = map_state_v2(base, state)
        
        assert result['temperature'] == v2_result['temperature']
