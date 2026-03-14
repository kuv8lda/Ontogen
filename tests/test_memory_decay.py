"""Tests for T-NATURAL-003: Memory Decay System."""
import pytest
import time
from src.core.memory_decay import MemoryDecayTracker


def test_initial_retention_high():
    """Свежее воспоминание имеет высокий retention."""
    tracker = MemoryDecayTracker(half_life_days=7.0)
    tracker.record_access("mem1")
    
    retention = tracker.calculate_retention("mem1", base_importance=0.5)
    assert retention > 0.45


def test_decay_over_time():
    """Retention снижается со временем."""
    tracker = MemoryDecayTracker(half_life_days=0.001)  # ~86 секунд
    tracker.record_access("mem1")
    
    # Сразу после доступа
    retention_now = tracker.calculate_retention("mem1", base_importance=0.5)
    
    # Симулируем прошедшее время
    tracker.last_access["mem1"] -= 200  # 200 секунд назад
    retention_later = tracker.calculate_retention("mem1", base_importance=0.5)
    
    assert retention_later < retention_now


def test_access_frequency_boosts_retention():
    """Частый доступ повышает retention."""
    tracker = MemoryDecayTracker(half_life_days=7.0)
    
    # Одиночный доступ
    tracker.record_access("mem1")
    retention_single = tracker.calculate_retention("mem1", base_importance=0.5)
    
    # Множественные доступы
    for _ in range(10):
        tracker.record_access("mem2")
    retention_multiple = tracker.calculate_retention("mem2", base_importance=0.5)
    
    assert retention_multiple > retention_single


def test_importance_affects_retention():
    """Важность влияет на retention."""
    tracker = MemoryDecayTracker(half_life_days=7.0)
    tracker.record_access("mem1")
    tracker.record_access("mem2")
    
    retention_low = tracker.calculate_retention("mem1", base_importance=0.2)
    retention_high = tracker.calculate_retention("mem2", base_importance=0.9)
    
    assert retention_high > retention_low


def test_should_forget_low_retention():
    """Низкий retention приводит к забыванию."""
    tracker = MemoryDecayTracker(half_life_days=0.001)
    tracker.record_access("mem1")
    
    # Симулируем давний доступ
    tracker.last_access["mem1"] -= 1000
    
    assert tracker.should_forget("mem1", base_importance=0.3, threshold=0.1) is True


def test_should_not_forget_high_retention():
    """Высокий retention предотвращает забывание."""
    tracker = MemoryDecayTracker(half_life_days=7.0)
    tracker.record_access("mem1")
    
    assert tracker.should_forget("mem1", base_importance=0.8, threshold=0.1) is False


def test_importance_boost():
    """Boost важности повышает retention."""
    tracker = MemoryDecayTracker(half_life_days=7.0)
    tracker.record_access("mem1")
    
    retention_before = tracker.calculate_retention("mem1", base_importance=0.5)
    
    tracker.boost_importance("mem1", boost=0.2)
    retention_after = tracker.calculate_retention("mem1", base_importance=0.5)
    
    assert retention_after > retention_before


def test_importance_boost_capped():
    """Boost важности ограничен."""
    tracker = MemoryDecayTracker(half_life_days=7.0)
    
    # Множественные boosts
    for _ in range(10):
        tracker.boost_importance("mem1", boost=0.2)
    
    assert tracker.importance_boost["mem1"] <= 0.5


def test_unaccessed_memory_low_retention():
    """Неиспользуемое воспоминание имеет низкий retention."""
    tracker = MemoryDecayTracker(half_life_days=7.0)
    
    # Никогда не было доступа
    retention = tracker.calculate_retention("mem_never_accessed", base_importance=0.5)
    
    # Должен быть низкий из-за отсутствия записи доступа
    assert retention < 0.6


def test_get_stats():
    """Статистика tracker корректна."""
    tracker = MemoryDecayTracker(half_life_days=7.0)
    
    tracker.record_access("mem1")
    tracker.record_access("mem1")
    tracker.record_access("mem2")
    tracker.boost_importance("mem1", 0.1)
    
    stats = tracker.get_stats()
    
    assert stats["tracked_memories"] == 2
    assert stats["total_accesses"] == 3
    assert stats["boosted_memories"] == 1
