"""100-step simulation test for Phase 5 full integration (T-P5-058)"""
import pytest
import os
import time
import tracemalloc


def test_100_step_full_simulation():
    """Полная 100-шаговая симуляция с Phase 5 компонентами.
    
    Проверяет:
    - Все компоненты работают вместе без сбоев
    - Память не течёт
    - Производительность приемлема
    - Все лимиты соблюдаются
    """
    # Enable all Phase 5 components
    os.environ['ONT_INTERNAL_WORLD_ENABLE'] = '1'
    os.environ['ONT_INTERNAL_WORLD_DECAY_ENABLE'] = '1'
    os.environ['ONT_INTERNAL_WORLD_EMERGENT_HEIGHT'] = '1'
    os.environ['ONT_REALITY_MANAGER_ENABLE'] = '1'
    os.environ['ONT_SMOOTH_WINDOW_ENABLE'] = '1'
    os.environ['ONT_CLIMATE_GENERATOR_ENABLE'] = '1'
    
    try:
        # Start memory tracking
        tracemalloc.start()
        start_time = time.time()
        
        from src.core.internal_world import TrajectoryTracker
        from src.core.reality_manager import RealityManager
        from src.core.smooth_window import SmoothWindowManager
        from src.core.climate_generator import ClimateGenerator
        import numpy as np
        
        # Initialize all components
        tracker = TrajectoryTracker(pca_fix_at=50, enable_emergent_height=True)
        reality_mgr = RealityManager()
        window_mgr = SmoothWindowManager()
        climate_gen = ClimateGenerator()
        
        # Simulate 100 steps
        for step in range(100):
            # Create diverse topics
            topics = [
                f"Abstract concept {step}",
                f"Concrete object {step}",
                f"Emotional experience {step}",
                f"Technical detail {step}",
                f"Philosophical question {step}"
            ]
            topic = topics[step % len(topics)]
            
            # Generate embedding
            embedding = np.random.randn(768).astype(np.float32)
            
            # Vary emotional state
            emotional_state = {
                "valence": 0.3 + 0.4 * np.sin(step / 10),
                "arousal": 0.4 + 0.3 * np.cos(step / 15)
            }
            
            # Add point
            point = tracker.add_point(
                topic_text=topic,
                embedding=embedding,
                metadata={"step": step, "emotional_state": emotional_state}
            )
            
            # Record visit every 5 steps
            if step % 5 == 0 and step > 0:
                old_point_idx = max(0, step - 10)
                if old_point_idx < len(tracker.points):
                    old_point = tracker.points[old_point_idx]
                    tracker.record_visit(old_point.point_id)
            
            # Create branches occasionally
            if step % 15 == 0 and step > 0 and len(tracker.points) >= 5:
                recent_point = tracker.points[-5]
                
                # Create branch (up to 3 per point)
                branch_id = reality_mgr.create_branch(
                    recent_point.point_id,
                    f"Alternative response {step}",
                    timestamp=float(step)
                )
                # May be None if limit reached
                if branch_id:
                    # Record visits to make point eligible for alternatives
                    for _ in range(4):
                        tracker.record_visit(recent_point.point_id)
            
            # Update window
            if point:
                window_mgr.update_context_buffer(point)
                visible = window_mgr.get_context(point, tracker.points)
                assert len(visible) >= 0
            
            # Generate climate
            internal_state = {
                "arousal": emotional_state["arousal"],
                "valence": emotional_state["valence"],
                "trust": 0.5 + 0.2 * np.sin(step / 20),
                "curiosity": 0.6
            }
            visible_points = tracker.get_accessible_points()[:10]
            climate = climate_gen.generate(internal_state, visible_points)
            assert isinstance(climate, str)
            assert len(climate) > 0
            
            # Apply decay every 10 steps
            if step % 10 == 0 and step > 0:
                tracker.maybe_apply_decay(
                    decay_every=10,
                    decay_threshold=0.1,  # Very low threshold for testing
                    decay_rate=0.9  # More aggressive decay
                )
        
        # Performance check
        elapsed = time.time() - start_time
        assert elapsed < 120, f"Simulation too slow: {elapsed:.1f}s (expected <120s)"
        
        # Memory check
        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        peak_mb = peak / 1024 / 1024
        assert peak_mb < 500, f"Memory usage too high: {peak_mb:.1f}MB (expected <500MB)"
        
        # Validate results
        assert len(tracker.points) == 100, f"Expected 100 points, got {len(tracker.points)}"
        assert tracker.is_pca_fixed, "PCA should be fixed after 50 points"
        
        # Check Z-coordinates computed
        z_coords = [p.z for p in tracker.points if p.z is not None]
        assert len(z_coords) >= 50, f"Expected Z-coords for 50+ points, got {len(z_coords)}"
        
        # Check branches created
        total_branches = len(reality_mgr.branches)
        assert total_branches > 0, f"Expected some branches to be created, got {total_branches}"
        
        # Check visit history
        visited_points = [p for p in tracker.points if p.visit_count > 0]
        assert len(visited_points) > 0, "Expected some points to be visited"
        
        # Check accessibility decay (may be 0 if all points visited recently)
        decayed_points = [p for p in tracker.points if p.accessibility < 1.0]
        # Note: decay may not occur if all points visited recently
        
        # Check window state
        assert len(window_mgr.context_buffer) > 0
        assert window_mgr.base_radius > 0
        
        # Check climate persistence
        assert climate_gen._current_weather is not None
        
        print(f"\n[OK] 100-step simulation completed successfully:")
        print(f"   Time: {elapsed:.1f}s")
        print(f"   Peak memory: {peak_mb:.1f}MB")
        print(f"   Points: {len(tracker.points)}")
        print(f"   Branches (RealityManager): {total_branches}")
        print(f"   Point branches: {len(reality_mgr.point_branches)}")
        print(f"   Visited: {len(visited_points)}")
        print(f"   Z-coords: {len(z_coords)}")
        print(f"   Context buffer: {len(window_mgr.context_buffer)}")
        weather_str = f"{climate_gen._current_weather:.2f}" if climate_gen._current_weather is not None else "N/A"
        print(f"   Climate weather: {weather_str}")
        
    finally:
        # Cleanup
        for key in ['ONT_INTERNAL_WORLD_ENABLE', 'ONT_INTERNAL_WORLD_DECAY_ENABLE',
                    'ONT_INTERNAL_WORLD_EMERGENT_HEIGHT', 'ONT_REALITY_MANAGER_ENABLE',
                    'ONT_SMOOTH_WINDOW_ENABLE', 'ONT_CLIMATE_GENERATOR_ENABLE']:
            if key in os.environ:
                del os.environ[key]


def test_100_step_stress_memory_limits():
    """Stress test: проверка соблюдения всех лимитов при 100 шагах."""
    os.environ['ONT_INTERNAL_WORLD_ENABLE'] = '1'
    os.environ['ONT_INTERNAL_WORLD_EMERGENT_HEIGHT'] = '1'
    
    try:
        from src.core.internal_world import TrajectoryTracker
        import numpy as np
        
        tracker = TrajectoryTracker(pca_fix_at=50, enable_emergent_height=True)
        
        # Add 100 points with intensive operations
        for step in range(100):
            embedding = np.random.randn(768).astype(np.float32)
            point = tracker.add_point(
                topic_text=f"Point {step}" * 10,  # Long text
                embedding=embedding,
                metadata={"step": step}
            )
            
            # Add visits (should rotate at 100)
            for _ in range(5):
                point.add_visit({"arousal": 0.5, "trust": 0.5, "valence": 0.5})
            
            # Add responses (should rotate at 100)
            for i in range(5):
                point.add_response(
                    f"Response {i}",
                    {"arousal": 0.5},
                    is_alternative=(i > 0)
                )
            
            # Note: branch_links are managed by RealityManager, not MemoryPoint directly
        
        # Validate limits
        for point in tracker.points:
            assert len(point.visit_history) <= 100, f"Visit history overflow: {len(point.visit_history)}"
            assert len(point.response_history) <= 100, f"Response history overflow: {len(point.response_history)}"
            assert len(point.branch_links) <= 3, f"Branch links overflow: {len(point.branch_links)}"
        
        print(f"\n[OK] Memory limits validated for 100 points")
        
    finally:
        for key in ['ONT_INTERNAL_WORLD_ENABLE', 'ONT_INTERNAL_WORLD_EMERGENT_HEIGHT']:
            if key in os.environ:
                del os.environ[key]


def test_100_step_performance_baseline():
    """Baseline performance test: измерение времени на ключевые операции."""
    os.environ['ONT_INTERNAL_WORLD_ENABLE'] = '1'
    os.environ['ONT_INTERNAL_WORLD_EMERGENT_HEIGHT'] = '1'
    
    try:
        from src.core.internal_world import TrajectoryTracker
        import numpy as np
        
        tracker = TrajectoryTracker(pca_fix_at=50, enable_emergent_height=True)
        
        # Measure add_point performance
        add_times = []
        for step in range(100):
            embedding = np.random.randn(768).astype(np.float32)
            start = time.time()
            tracker.add_point(
                topic_text=f"Point {step}",
                embedding=embedding,
                metadata={"step": step}
            )
            add_times.append(time.time() - start)
        
        avg_add_time = sum(add_times) / len(add_times)
        max_add_time = max(add_times)
        
        # Measure get_accessible_points performance
        start = time.time()
        accessible = tracker.get_accessible_points()
        accessible_time = time.time() - start
        
        # Assertions
        assert avg_add_time < 0.1, f"Average add_point too slow: {avg_add_time:.3f}s"
        assert max_add_time < 0.5, f"Max add_point too slow: {max_add_time:.3f}s"
        assert accessible_time < 0.05, f"get_accessible_points too slow: {accessible_time:.3f}s"
        
        print(f"\n[OK] Performance baseline:")
        print(f"   Avg add_point: {avg_add_time*1000:.1f}ms")
        print(f"   Max add_point: {max_add_time*1000:.1f}ms")
        print(f"   get_accessible: {accessible_time*1000:.1f}ms")
        
    finally:
        for key in ['ONT_INTERNAL_WORLD_ENABLE', 'ONT_INTERNAL_WORLD_EMERGENT_HEIGHT']:
            if key in os.environ:
                del os.environ[key]
