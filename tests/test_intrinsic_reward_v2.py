"""Tests for IntrinsicRewardV2 (T-P4-042)."""
import pytest
from src.core.intrinsic_reward_v2 import IntrinsicRewardV2


def test_basic_computation():
    """Базовое вычисление reward."""
    ir = IntrinsicRewardV2()
    result = ir.compute(novelty=0.8, surprise=0.6, prediction_error=0.4)
    
    assert 'reward' in result
    assert 0.0 <= result['reward'] <= 10.0
    assert 'components_raw' in result
    assert 'weights' in result


def test_weight_normalization():
    """Веса нормализуются к сумме 1.0."""
    ir = IntrinsicRewardV2(w_novelty=2.0, w_surprise=3.0, w_pred_err=5.0)
    
    total = sum(ir.weights.values())
    assert abs(total - 1.0) < 1e-6


def test_adaptive_weights():
    """Веса адаптируются при положительной обратной связи."""
    ir = IntrinsicRewardV2()
    initial_weights = dict(ir.weights)
    
    # Compute reward
    ir.compute(novelty=0.8, surprise=0.6)
    
    # Positive feedback
    ir.adapt_weights(feedback=0.5)
    
    # Веса должны измениться
    assert ir.weights != initial_weights
    # Сумма должна остаться 1.0
    assert abs(sum(ir.weights.values()) - 1.0) < 1e-6


def test_component_normalization():
    """Компоненты нормализуются через z-score."""
    ir = IntrinsicRewardV2()
    
    # Несколько вычислений для накопления статистики
    for i in range(10):
        ir.compute(novelty=0.5 + i * 0.05, surprise=0.3)
    
    result = ir.compute(novelty=0.9, surprise=0.3)
    
    # После накопления статистики нормализация должна работать
    assert 'components_norm' in result
    assert len(result['components_norm']) == 5


def test_stats_reporting():
    """Статистика корректно возвращается."""
    ir = IntrinsicRewardV2()
    ir.compute(novelty=0.7, surprise=0.5)
    
    stats = ir.get_stats()
    
    assert 'weights' in stats
    assert 'reward_mean' in stats
    assert 'component_stats' in stats
    assert stats['reward_history_size'] == 1


def test_zero_feedback_no_change():
    """Нулевая обратная связь не меняет веса."""
    ir = IntrinsicRewardV2()
    ir.compute(novelty=0.5, surprise=0.5)
    
    initial_weights = dict(ir.weights)
    ir.adapt_weights(feedback=0.0)
    
    assert ir.weights == initial_weights
