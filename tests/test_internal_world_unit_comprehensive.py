"""Comprehensive Unit Tests for Internal World MVP (T-P5-056)
Target: 85% coverage for MemoryPoint, TrajectoryTracker, SemanticWindow
"""
import pytest
import numpy as np
import time
from src.core.internal_world import MemoryPoint, TrajectoryTracker, SemanticWindow


# ============================================================================
# MemoryPoint Tests (Phase 5 Extensions)
# ============================================================================

class TestMemoryPointBasics:
    """Basic MemoryPoint functionality."""
    
    def test_memory_point_creation(self):
        """Create MemoryPoint with all fields."""
        emb = np.random.rand(384)
        point = MemoryPoint(
            x=1.5, y=2.5, topic_text="test topic",
            embedding=emb, timestamp=time.time()
        )
        assert point.x == 1.5
        assert point.y == 2.5
        assert point.topic_text == "test topic"
        assert point.visit_count == 0
        assert point.accessibility == 1.0
        assert len(point.attachments) == 0
    
    def test_memory_point_with_metadata(self):
        """Create MemoryPoint with metadata."""
        emb = np.random.rand(384)
        metadata = {"source": "dialogue", "confidence": 0.95}
        point = MemoryPoint(
            x=0, y=0, topic_text="test",
            embedding=emb, timestamp=time.time(),
            metadata=metadata
        )
        assert point.metadata["source"] == "dialogue"
        assert point.metadata["confidence"] == 0.95
    
    def test_memory_point_z_coordinate(self):
        """MemoryPoint has z coordinate (emergent height)."""
        emb = np.random.rand(384)
        point = MemoryPoint(
            x=0, y=0, topic_text="test",
            embedding=emb, timestamp=time.time(), z=0.5
        )
        assert point.z == 0.5


class TestMemoryPointVisitHistory:
    """Test visit_history tracking."""
    
    def test_add_visit_records_state(self):
        """add_visit() records internal state snapshot."""
        emb = np.random.rand(384)
        point = MemoryPoint(
            x=0, y=0, topic_text="test",
            embedding=emb, timestamp=time.time()
        )
        
        state = {"arousal": 0.7, "trust": 0.6, "valence": 0.8, "curiosity": 0.5}
        point.add_visit(state)
        
        assert len(point.visit_history) == 1
        assert point.visit_history[0]["arousal"] == 0.7
        assert point.visit_history[0]["trust"] == 0.6
    
    def test_add_visit_multiple_times(self):
        """add_visit() can be called multiple times."""
        emb = np.random.rand(384)
        point = MemoryPoint(
            x=0, y=0, topic_text="test",
            embedding=emb, timestamp=time.time()
        )
        
        for i in range(5):
            state = {"arousal": 0.5 + i * 0.1, "trust": 0.5, "valence": 0.5, "curiosity": 0.5}
            point.add_visit(state)
        
        assert len(point.visit_history) == 5
    
    def test_add_visit_respects_max_100(self):
        """add_visit() rotates when exceeding 100 records."""
        emb = np.random.rand(384)
        point = MemoryPoint(
            x=0, y=0, topic_text="test",
            embedding=emb, timestamp=time.time()
        )
        
        state = {"arousal": 0.5, "trust": 0.5, "valence": 0.5, "curiosity": 0.5}
        for _ in range(150):
            point.add_visit(state)
        
        assert len(point.visit_history) == 100
    
    def test_add_visit_with_missing_state_fields(self):
        """add_visit() handles missing state fields with defaults."""
        emb = np.random.rand(384)
        point = MemoryPoint(
            x=0, y=0, topic_text="test",
            embedding=emb, timestamp=time.time()
        )
        
        state = {"arousal": 0.7}  # Missing other fields
        point.add_visit(state)
        
        assert point.visit_history[0]["arousal"] == 0.7
        assert point.visit_history[0]["trust"] == 0.5  # Default
        assert point.visit_history[0]["valence"] == 0.5  # Default


class TestMemoryPointResponseHistory:
    """Test response_history tracking."""
    
    def test_add_response_records_text(self):
        """add_response() records agent response."""
        emb = np.random.rand(384)
        point = MemoryPoint(
            x=0, y=0, topic_text="test",
            embedding=emb, timestamp=time.time()
        )
        
        state = {"arousal": 0.5, "trust": 0.5, "valence": 0.5}
        point.add_response("This is a response", state)
        
        assert len(point.response_history) == 1
        assert point.response_history[0]["response"] == "This is a response"
    
    def test_add_response_truncates_long_text(self):
        """add_response() truncates response to 200 chars."""
        emb = np.random.rand(384)
        point = MemoryPoint(
            x=0, y=0, topic_text="test",
            embedding=emb, timestamp=time.time()
        )
        
        long_response = "x" * 300
        state = {"arousal": 0.5, "trust": 0.5, "valence": 0.5}
        point.add_response(long_response, state)
        
        assert len(point.response_history[0]["response"]) == 200
    
    def test_add_response_with_alternative_flag(self):
        """add_response() marks alternative responses."""
        emb = np.random.rand(384)
        point = MemoryPoint(
            x=0, y=0, topic_text="test",
            embedding=emb, timestamp=time.time()
        )
        
        state = {"arousal": 0.5, "trust": 0.5, "valence": 0.5}
        point.add_response("Main response", state, is_alternative=False)
        point.add_response("Alt response", state, is_alternative=True)
        
        assert point.response_history[0]["is_alternative"] == False
        assert point.response_history[1]["is_alternative"] == True
    
    def test_add_response_respects_max_100(self):
        """add_response() rotates when exceeding 100 records."""
        emb = np.random.rand(384)
        point = MemoryPoint(
            x=0, y=0, topic_text="test",
            embedding=emb, timestamp=time.time()
        )
        
        state = {"arousal": 0.5, "trust": 0.5, "valence": 0.5}
        for i in range(150):
            point.add_response(f"Response {i}", state)
        
        assert len(point.response_history) == 100


class TestMemoryPointAlternatives:
    """Test alternative response retrieval."""
    
    def test_get_all_alternatives_returns_alternatives(self):
        """get_all_alternatives() returns only alternative responses."""
        emb = np.random.rand(384)
        point = MemoryPoint(
            x=0, y=0, topic_text="test",
            embedding=emb, timestamp=time.time()
        )
        
        state = {"arousal": 0.5, "trust": 0.5, "valence": 0.5}
        point.add_response("Main", state, is_alternative=False)
        point.add_response("Alt1", state, is_alternative=True)
        point.add_response("Alt2", state, is_alternative=True)
        
        alts = point.get_all_alternatives()
        assert len(alts) == 2
        assert all(a["is_alternative"] for a in alts)
    
    def test_get_all_alternatives_max_3(self):
        """get_all_alternatives() returns max 3 alternatives."""
        emb = np.random.rand(384)
        point = MemoryPoint(
            x=0, y=0, topic_text="test",
            embedding=emb, timestamp=time.time()
        )
        
        state = {"arousal": 0.5, "trust": 0.5, "valence": 0.5}
        for i in range(10):
            point.add_response(f"Alt{i}", state, is_alternative=True)
        
        alts = point.get_all_alternatives()
        assert len(alts) == 3  # Last 3
    
    def test_get_all_alternatives_empty(self):
        """get_all_alternatives() returns empty list if no alternatives."""
        emb = np.random.rand(384)
        point = MemoryPoint(
            x=0, y=0, topic_text="test",
            embedding=emb, timestamp=time.time()
        )
        
        state = {"arousal": 0.5, "trust": 0.5, "valence": 0.5}
        point.add_response("Main", state, is_alternative=False)
        
        alts = point.get_all_alternatives()
        assert len(alts) == 0


class TestMemoryPointSize:
    """Test visual size calculation."""
    
    def test_calculate_size_no_visits(self):
        """calculate_size() returns 0 for new point."""
        emb = np.random.rand(384)
        point = MemoryPoint(
            x=0, y=0, topic_text="test",
            embedding=emb, timestamp=time.time()
        )
        
        size = point.calculate_size()
        assert size == 0.0
    
    def test_calculate_size_with_visits(self):
        """calculate_size() increases with visit_count."""
        emb = np.random.rand(384)
        point = MemoryPoint(
            x=0, y=0, topic_text="test",
            embedding=emb, timestamp=time.time()
        )
        
        point.visit_count = 5
        size = point.calculate_size()
        assert size > 0.0
        assert size <= 1.0
    
    def test_calculate_size_with_attachments(self):
        """calculate_size() increases with attachments."""
        emb = np.random.rand(384)
        point = MemoryPoint(
            x=0, y=0, topic_text="test",
            embedding=emb, timestamp=time.time()
        )
        
        point.attachments = [{"type": "insight", "content": "test"}] * 3
        size = point.calculate_size()
        assert size > 0.0
    
    def test_calculate_size_with_emotional_trace(self):
        """calculate_size() includes emotional intensity."""
        emb = np.random.rand(384)
        point = MemoryPoint(
            x=0, y=0, topic_text="test",
            embedding=emb, timestamp=time.time()
        )
        
        point.emotional_trace = [(time.time(), 0.8)] * 5
        size = point.calculate_size()
        assert size > 0.0
    
    def test_calculate_size_bounded(self):
        """calculate_size() never exceeds 1.0."""
        emb = np.random.rand(384)
        point = MemoryPoint(
            x=0, y=0, topic_text="test",
            embedding=emb, timestamp=time.time()
        )
        
        point.visit_count = 100
        point.attachments = [{"type": "insight", "content": "test"}] * 100
        point.emotional_trace = [(time.time(), 1.0)] * 100
        
        size = point.calculate_size()
        assert size <= 1.0


# ============================================================================
# TrajectoryTracker Tests (Edge Cases & Error Handling)
# ============================================================================

class TestTrajectoryTrackerEdgeCases:
    """Edge cases for TrajectoryTracker."""
    
    def test_add_point_with_none_embedding(self):
        """add_point() handles None embedding gracefully."""
        tracker = TrajectoryTracker()
        result = tracker.add_point("test", None)
        assert result is None
        assert len(tracker.points) == 0
    
    def test_add_point_with_empty_embedding(self):
        """add_point() handles empty embedding."""
        tracker = TrajectoryTracker()
        result = tracker.add_point("test", np.array([]))
        assert result is None
        assert len(tracker.points) == 0
    
    def test_add_point_truncates_long_topic(self):
        """add_point() truncates topic_text to 100 chars."""
        tracker = TrajectoryTracker()
        long_topic = "x" * 200
        emb = np.random.rand(384)
        point = tracker.add_point(long_topic, emb)
        
        assert len(point.topic_text) == 100
    
    def test_record_visit_nonexistent_point(self):
        """record_visit() handles nonexistent point_id gracefully."""
        tracker = TrajectoryTracker()
        tracker.record_visit("nonexistent")  # Should not raise
        assert len(tracker.points) == 0
    
    def test_add_attachment_nonexistent_point(self):
        """add_attachment() handles nonexistent point_id gracefully."""
        tracker = TrajectoryTracker()
        tracker.add_attachment("nonexistent", "insight", "content")  # Should not raise
        assert len(tracker.points) == 0
    
    def test_get_point_by_id_not_found(self):
        """get_point_by_id() returns None if not found."""
        tracker = TrajectoryTracker()
        result = tracker.get_point_by_id("nonexistent")
        assert result is None
    
    def test_get_current_position_empty(self):
        """get_current_position() returns None for empty tracker."""
        tracker = TrajectoryTracker()
        result = tracker.get_current_position()
        assert result is None


class TestTrajectoryTrackerDecay:
    """Decay functionality edge cases."""
    
    def test_apply_decay_empty_tracker(self):
        """apply_decay() handles empty tracker."""
        tracker = TrajectoryTracker()
        tracker.apply_decay(decay_threshold=300.0, decay_rate=0.95)  # Should not raise
        assert len(tracker.points) == 0
    
    def test_apply_decay_single_point(self):
        """apply_decay() works with single point."""
        tracker = TrajectoryTracker()
        emb = np.random.rand(384)
        point = tracker.add_point("test", emb)
        point.timestamp = time.time() - 301.0
        
        tracker.apply_decay(decay_threshold=300.0, decay_rate=0.95)
        assert point.accessibility < 1.0
    
    def test_decay_rate_zero(self):
        """apply_decay() with rate=0 reduces accessibility to 0."""
        tracker = TrajectoryTracker()
        emb = np.random.rand(384)
        point = tracker.add_point("test", emb)
        point.timestamp = time.time() - 301.0
        
        tracker.apply_decay(decay_threshold=300.0, decay_rate=0.0)
        assert point.accessibility == 0.0
    
    def test_decay_rate_one(self):
        """apply_decay() with rate=1.0 doesn't change accessibility."""
        tracker = TrajectoryTracker()
        emb = np.random.rand(384)
        point = tracker.add_point("test", emb)
        point.timestamp = time.time() - 301.0
        initial = point.accessibility
        
        tracker.apply_decay(decay_threshold=300.0, decay_rate=1.0)
        assert point.accessibility == initial
    
    def test_get_accessible_points_empty_tracker(self):
        """get_accessible_points() returns empty list for empty tracker."""
        tracker = TrajectoryTracker()
        result = tracker.get_accessible_points(threshold=0.3)
        assert result == []
    
    def test_get_accessible_points_all_inaccessible(self):
        """get_accessible_points() returns empty if all below threshold."""
        tracker = TrajectoryTracker()
        emb = np.random.rand(384)
        point = tracker.add_point("test", emb)
        point.accessibility = 0.2
        
        result = tracker.get_accessible_points(threshold=0.3)
        assert result == []


class TestTrajectoryTrackerRecordVisit:
    """record_visit() with state tracking."""
    
    def test_record_visit_with_state(self):
        """record_visit() records state in visit_history."""
        tracker = TrajectoryTracker()
        emb = np.random.rand(384)
        point = tracker.add_point("test", emb)
        
        state = {"arousal": 0.7, "trust": 0.6, "valence": 0.8, "curiosity": 0.5}
        tracker.record_visit(point.point_id, state)
        
        assert len(point.visit_history) == 1
        assert point.visit_count == 1
    
    def test_record_visit_updates_emotional_trace(self):
        """record_visit() updates emotional_trace."""
        tracker = TrajectoryTracker()
        emb = np.random.rand(384)
        point = tracker.add_point("test", emb)
        
        state = {"arousal": 0.7, "trust": 0.6, "valence": 0.8, "curiosity": 0.5}
        tracker.record_visit(point.point_id, state)
        
        assert len(point.emotional_trace) == 1
        assert point.emotional_trace[0][1] == 0.7  # arousal
    
    def test_record_visit_emotional_trace_max_100(self):
        """record_visit() rotates emotional_trace at 100."""
        tracker = TrajectoryTracker()
        emb = np.random.rand(384)
        point = tracker.add_point("test", emb)
        
        state = {"arousal": 0.7, "trust": 0.6, "valence": 0.8, "curiosity": 0.5}
        for _ in range(150):
            tracker.record_visit(point.point_id, state)
        
        assert len(point.emotional_trace) == 100


class TestTrajectoryTrackerPCA:
    """PCA fixation and coordinate stability."""
    
    def test_pca_fix_at_custom_threshold(self):
        """TrajectoryTracker respects custom pca_fix_at."""
        tracker = TrajectoryTracker(pca_fix_at=20)
        
        for i in range(20):
            emb = np.random.rand(384)
            tracker.add_point(f"point {i}", emb)
        
        assert tracker.is_pca_fixed
    
    def test_pca_components_shape(self):
        """PCA components have correct shape."""
        tracker = TrajectoryTracker(pca_fix_at=10)
        
        for i in range(10):
            emb = np.random.rand(384)
            tracker.add_point(f"point {i}", emb)
        
        assert tracker.pca_components.shape == (2, 384)
        assert tracker.pca_mean.shape == (384,)
    
    def test_coordinates_deterministic_after_fix(self):
        """Coordinates are deterministic after PCA fix with same embeddings."""
        # Use fixed seed for reproducibility
        np.random.seed(42)
        embeddings = [np.random.rand(384) for _ in range(12)]
        
        tracker1 = TrajectoryTracker(pca_fix_at=10)
        for i in range(10):
            tracker1.add_point(f"p{i}", embeddings[i])
        tracker1.add_point("test1", embeddings[10])
        tracker1.add_point("test2", embeddings[11])
        
        np.random.seed(42)
        embeddings2 = [np.random.rand(384) for _ in range(12)]
        
        tracker2 = TrajectoryTracker(pca_fix_at=10)
        for i in range(10):
            tracker2.add_point(f"p{i}", embeddings2[i])
        tracker2.add_point("test1", embeddings2[10])
        tracker2.add_point("test2", embeddings2[11])
        
        # Last two points should have same coordinates (deterministic)
        assert abs(tracker1.points[-2].x - tracker2.points[-2].x) < 1e-6
        assert abs(tracker1.points[-2].y - tracker2.points[-2].y) < 1e-6


# ============================================================================
# SemanticWindow Tests (Edge Cases)
# ============================================================================

class TestSemanticWindowEdgeCases:
    """Edge cases for SemanticWindow."""
    
    def test_window_no_center(self):
        """get_visible_points() returns empty without center."""
        window = SemanticWindow(base_radius=5.0)
        tracker = TrajectoryTracker()
        
        result = window.get_visible_points(tracker)
        assert result == []
    
    def test_window_expand_no_center(self):
        """expand_towards() handles no center gracefully."""
        window = SemanticWindow(base_radius=5.0)
        emb = np.random.rand(384)
        point = MemoryPoint(x=0, y=0, topic_text="test", embedding=emb, timestamp=0.0)
        
        window.expand_towards(point, reason="test")  # Should not raise
        assert window.current_radius == 5.0  # Unchanged
    
    def test_window_contract_below_minimum(self):
        """contract() respects minimum radius."""
        window = SemanticWindow(base_radius=5.0)
        emb = np.random.rand(384)
        point = MemoryPoint(x=0, y=0, topic_text="test", embedding=emb, timestamp=0.0)
        window.update_center(point)
        
        for _ in range(100):
            window.contract(reason="test", rate=1.0)
        
        min_radius = 5.0 * 0.5
        assert window.current_radius >= min_radius
    
    def test_window_contract_on_state_no_center(self):
        """maybe_contract_on_state() contracts even without center (state-based)."""
        window = SemanticWindow(base_radius=5.0)
        old_radius = window.current_radius
        window.maybe_contract_on_state(arousal=0.2, trust=0.5, intent='none')  # Should not raise
        # Contraction happens based on state, not center
        assert window.current_radius < old_radius
    
    def test_window_expand_boundary_empty_trajectory(self):
        """maybe_expand_towards_boundary() handles empty trajectory."""
        window = SemanticWindow(base_radius=5.0)
        tracker = TrajectoryTracker()
        emb = np.random.rand(384)
        point = MemoryPoint(x=0, y=0, topic_text="test", embedding=emb, timestamp=0.0)
        
        window.maybe_expand_towards_boundary(tracker, point)  # Should not raise
        assert window.current_radius == 5.0


class TestSemanticWindowIntegration:
    """Integration tests for SemanticWindow."""
    
    def test_window_state_contraction_priority(self):
        """State contraction stops at first matching condition."""
        window = SemanticWindow(base_radius=5.0)
        emb = np.random.rand(384)
        point = MemoryPoint(x=0, y=0, topic_text="test", embedding=emb, timestamp=0.0)
        window.update_center(point)
        
        old_radius = window.current_radius
        
        # Low arousal AND low trust AND threat
        window.maybe_contract_on_state(arousal=0.2, trust=0.3, intent='threat')
        
        # Should contract (stops at first condition: low_arousal)
        assert window.current_radius < old_radius
    
    def test_window_visible_points_with_decay(self):
        """get_visible_points() respects accessibility threshold."""
        tracker = TrajectoryTracker(pca_fix_at=50)
        window = SemanticWindow(base_radius=5.0)
        
        emb_center = np.random.rand(384)
        center = tracker.add_point("center", emb_center)
        window.update_center(center)
        
        # Add nearby points
        for i in range(5):
            emb = np.random.rand(384)
            p = tracker.add_point(f"p{i}", emb)
            p.x = center.x + i * 0.1
            p.y = center.y
        
        # Make some inaccessible
        tracker.points[1].accessibility = 0.2
        tracker.points[2].accessibility = 0.1
        
        visible = window.get_visible_points(tracker, accessibility_threshold=0.3)
        
        # Should exclude inaccessible points
        for p in visible:
            assert p.accessibility > 0.3


# ============================================================================
# Integration Tests
# ============================================================================

class TestInternalWorldIntegration:
    """Integration tests across components."""
    
    def test_full_workflow_add_visit_decay(self):
        """Full workflow: add point → visit → decay."""
        tracker = TrajectoryTracker(pca_fix_at=50)
        
        emb = np.random.rand(384)
        point = tracker.add_point("test", emb)
        
        state = {"arousal": 0.7, "trust": 0.6, "valence": 0.8, "curiosity": 0.5}
        tracker.record_visit(point.point_id, state)
        
        assert point.visit_count == 1
        assert point.accessibility == 1.0
        
        # Simulate time passing (set both timestamp and last_visit to old time)
        old_time = time.time() - 301.0
        point.timestamp = old_time
        point.last_visit = old_time  # Ensure decay applies
        tracker.apply_decay(decay_threshold=300.0, decay_rate=0.95)
        
        assert point.accessibility < 1.0
    
    def test_window_with_trajectory(self):
        """SemanticWindow works with populated trajectory."""
        tracker = TrajectoryTracker(pca_fix_at=50)
        window = SemanticWindow(base_radius=3.0)
        
        # Add 10 points
        for i in range(10):
            emb = np.random.rand(384)
            tracker.add_point(f"point {i}", emb)
        
        # Set center to first point
        window.update_center(tracker.points[0])
        
        # Get visible points
        visible = window.get_visible_points(tracker)
        
        assert len(visible) > 0
        assert len(visible) <= 10
    
    def test_multiple_visits_and_responses(self):
        """Point tracks multiple visits and responses."""
        tracker = TrajectoryTracker()
        emb = np.random.rand(384)
        point = tracker.add_point("test", emb)
        
        state = {"arousal": 0.5, "trust": 0.5, "valence": 0.5, "curiosity": 0.5}
        
        # Multiple visits
        for i in range(3):
            tracker.record_visit(point.point_id, state)
            point.add_response(f"Response {i}", state, is_alternative=(i > 0))
        
        assert point.visit_count == 3
        assert len(point.response_history) == 3
        assert len(point.get_all_alternatives()) == 2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
