"""Internal World: Memory as Locations (T-P4-049 Phase 1 MVP)"""
import json
import logging
import time
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
import numpy as np
from sklearn.decomposition import PCA
try:
    from .emergent_height import EmergentHeight
except ImportError:
    EmergentHeight = None

logger = logging.getLogger(__name__)


@dataclass
class MemoryPoint:
    """Single point in semantic space representing a memory/experience.
    
    Phase 5 extensions:
    - visit_history: detailed visit records (max 100)
    - response_history: agent responses at this point (max 100)
    - emotional_trace: arousal over time (max 100)
    - branch_links: alternative reality branches (max 3)
    - z: emergent height coordinate (Phase 5 Z-axis)
    - memory_id: link to Memory system record (unified decay)
    """
    x: float
    y: float
    topic_text: str
    embedding: np.ndarray
    timestamp: float
    metadata: Dict[str, Any] = field(default_factory=dict)
    visit_count: int = 0
    last_visit: Optional[float] = None
    accessibility: float = 1.0
    attachments: List[Dict[str, Any]] = field(default_factory=list)
    point_id: Optional[str] = None
    # Phase 5: Extended memory bags
    visit_history: List[Dict[str, Any]] = field(default_factory=list)
    response_history: List[Dict[str, Any]] = field(default_factory=list)
    emotional_trace: List[tuple] = field(default_factory=list)
    branch_links: Dict[str, str] = field(default_factory=dict)
    z: float = 0.0  # Emergent height
    memory_id: Optional[str] = None  # Link to Memory system
    
    def add_visit(self, state: Dict[str, float]) -> None:
        """Record visit with internal state snapshot (max 100 records).
        
        Args:
            state: Internal state dict with arousal, trust, valence, etc.
        """
        visit_record = {
            "timestamp": time.time(),
            "arousal": state.get("arousal", 0.0),
            "trust": state.get("trust", 0.5),
            "valence": state.get("valence", 0.5),
            "curiosity": state.get("curiosity", 0.5)
        }
        self.visit_history.append(visit_record)
        
        # Rotate if exceeds limit
        if len(self.visit_history) > 100:
            self.visit_history = self.visit_history[-100:]
    
    def add_response(self, response: str, state: Dict[str, float], is_alternative: bool = False, 
                    parent_timestamp: Optional[float] = None) -> None:
        """Record agent response at this point (max 100 records).
        
        Args:
            response: Agent's response text
            state: Internal state at time of response
            is_alternative: Whether this is an alternative branch
            parent_timestamp: Timestamp of parent response (for branching)
        """
        response_record = {
            "timestamp": time.time(),
            "response": response[:200],  # Truncate for memory
            "state": {
                "arousal": state.get("arousal", 0.0),
                "trust": state.get("trust", 0.5),
                "valence": state.get("valence", 0.5)
            },
            "is_alternative": is_alternative,
            "parent_timestamp": parent_timestamp
        }
        self.response_history.append(response_record)
        
        # Rotate if exceeds limit
        if len(self.response_history) > 100:
            self.response_history = self.response_history[-100:]
    
    def get_all_alternatives(self) -> List[Dict[str, Any]]:
        """Return all alternative responses (max 3)."""
        alternatives = [r for r in self.response_history if r.get("is_alternative", False)]
        return alternatives[-3:]  # Last 3 alternatives
    
    def calculate_size(self) -> float:
        """Calculate visual size based on visit_count, attachments, emotional intensity.
        
        Returns:
            Size value (0..1) for visualization
        """
        # Normalize visit_count (cap at 10)
        visit_component = min(self.visit_count / 10.0, 1.0) * 0.4
        
        # Attachments component
        attachment_component = min(len(self.attachments) / 5.0, 1.0) * 0.3
        
        # Emotional intensity (from emotional_trace)
        if self.emotional_trace:
            recent_arousal = [a for _, a in self.emotional_trace[-10:]]
            avg_arousal = sum(recent_arousal) / len(recent_arousal) if recent_arousal else 0.0
            emotional_component = avg_arousal * 0.3
        else:
            emotional_component = 0.0
        
        return visit_component + attachment_component + emotional_component


class TrajectoryTracker:
    """Tracks agent's trajectory through semantic space."""
    
    def __init__(self, pca_fix_at: int = 50, enable_emergent_height: bool = False, enable_graph_memory: bool = True):
        self.points: List[MemoryPoint] = []
        self.pca_fix_at = pca_fix_at
        self.pca_components: Optional[np.ndarray] = None
        self.pca_mean: Optional[np.ndarray] = None
        self.is_pca_fixed = False
        self._step_counter = 0  # for decay scheduling
        # Phase 5: Emergent height
        self.enable_emergent_height = enable_emergent_height and EmergentHeight is not None
        self.emergent_height = EmergentHeight() if self.enable_emergent_height else None
        # T-MEMORY-010: Sparse graph memory
        self.enable_graph_memory = enable_graph_memory
        self.graph = None
        if enable_graph_memory:
            try:
                from .graph_memory import GraphMemory
                self.graph = GraphMemory(k_neighbors=10)
            except ImportError:
                logger.warning("GraphMemory not available, falling back to O(N) search")
                self.enable_graph_memory = False
        
    def add_point(self, topic_text: str, embedding: np.ndarray, metadata: Optional[Dict] = None) -> Optional[MemoryPoint]:
        """Add new point to trajectory. Every experience becomes a point."""
        if embedding is None or len(embedding) == 0:
            logger.warning("internal_world.add_point.no_embedding")
            return None
            
        timestamp = time.time()
        point_id = f"p{len(self.points)}"
        
        # Compute coordinates
        if len(self.points) < self.pca_fix_at - 1:
            # Before fixation: recompute PCA every time
            x, y = self._compute_coordinates_dynamic(embedding)
        else:
            # At or after fixation: fix PCA and project
            if not self.is_pca_fixed:
                self._fix_pca()
            x, y = self._compute_coordinates_fixed(embedding)
        
        # Calculate Z coordinate (emergent height)
        z = 0.0
        if self.emergent_height:
            # Auto-calibrate after 50 points
            if len(self.points) == 50 and not self.emergent_height.is_calibrated:
                self.emergent_height.auto_calibrate(self.points)
            
            if self.emergent_height.is_calibrated:
                emotional_state = metadata.get("emotional_state") if metadata else None
                z = self.emergent_height.calculate_z(embedding, topic_text, emotional_state)
        
        point = MemoryPoint(
            x=x, y=y, z=z,
            topic_text=topic_text[:100],
            embedding=embedding,
            timestamp=timestamp,
            metadata=metadata or {},
            point_id=point_id
        )
        self.points.append(point)
        
        # T-MEMORY-010: Add to graph
        if self.graph is not None:
            self.graph.add_memory(point_id, embedding)
        
        # Recalibrate every 100 points
        if self.emergent_height and len(self.points) % 100 == 0:
            self.emergent_height.recalibrate(self.points)
        
        logger.info("internal_world.point_added", extra={
            "point_id": point_id,
            "x": round(x, 3),
            "y": round(y, 3),
            "z": round(z, 3),
            "topic_preview": topic_text[:50],
            "is_pca_fixed": self.is_pca_fixed,
            "emergent_height_enabled": self.enable_emergent_height
        })
        
        return point
    
    def _compute_coordinates_dynamic(self, new_embedding: np.ndarray) -> tuple:
        """Recompute PCA with all points including new one."""
        embeddings = [p.embedding for p in self.points] + [new_embedding]
        X = np.array(embeddings)
        
        if len(embeddings) < 2:
            return (0.0, 0.0)
        
        pca = PCA(n_components=2, random_state=42)
        coords = pca.fit_transform(X)
        
        # Fix sign for determinism
        if pca.components_[0, 0] < 0:
            pca.components_ *= -1
            coords *= -1
        
        # Update all existing points
        for i, point in enumerate(self.points):
            point.x, point.y = coords[i]
        
        # Return coordinates for new point
        return tuple(coords[-1])
    
    def _fix_pca(self):
        """Fix PCA components after reaching threshold."""
        if len(self.points) < 2:
            return
        
        embeddings = [p.embedding for p in self.points]
        X = np.array(embeddings)
        
        pca = PCA(n_components=2, random_state=42)
        pca.fit(X)
        
        # Fix sign
        if pca.components_[0, 0] < 0:
            pca.components_ *= -1
        
        self.pca_components = pca.components_.copy()
        self.pca_mean = pca.mean_.copy()
        self.is_pca_fixed = True
        
        explained_var = pca.explained_variance_ratio_.tolist()
        logger.info("internal_world.pca_fixed", extra={
            "num_points": len(self.points),
            "explained_variance_ratio": [round(v, 3) for v in explained_var]
        })
    
    def _compute_coordinates_fixed(self, embedding: np.ndarray) -> tuple:
        """Project embedding onto fixed PCA components."""
        centered = embedding - self.pca_mean
        coords = centered @ self.pca_components.T
        return (float(coords[0]), float(coords[1]))
    
    def add_attachment(self, point_id: str, attachment_type: str, content: str) -> None:
        """Attach insight/dialogue/creation to existing point."""
        point = self.get_point_by_id(point_id)
        if not point:
            logger.warning("internal_world.attachment.point_not_found", extra={"point_id": point_id})
            return
        
        attachment = {
            "type": attachment_type,
            "content": content,
            "created_at": time.time()
        }
        point.attachments.append(attachment)
        
        logger.info("internal_world.attachment_added", extra={
            "point_id": point_id,
            "type": attachment_type,
            "content_preview": content[:50]
        })
    
    def record_visit(self, point_id: str, state: Optional[Dict[str, float]] = None) -> None:
        """Record visit to point (increases visit_count, resets accessibility).
        
        Args:
            point_id: ID of point to visit
            state: Optional internal state snapshot for visit_history
        """
        point = self.get_point_by_id(point_id)
        if not point:
            return
        
        point.visit_count += 1
        point.last_visit = time.time()
        point.accessibility = 1.0
        
        # Phase 5: Record detailed visit
        if state:
            point.add_visit(state)
            # Update emotional trace
            arousal = state.get("arousal", 0.0)
            point.emotional_trace.append((time.time(), arousal))
            # Rotate if exceeds limit
            if len(point.emotional_trace) > 100:
                point.emotional_trace = point.emotional_trace[-100:]
        
        logger.info("internal_world.point_visited", extra={
            "point_id": point_id,
            "visit_count": point.visit_count,
            "has_state": state is not None
        })
    
    def get_trajectory(self) -> List[MemoryPoint]:
        """Return all points in chronological order."""
        return self.points.copy()
    
    def get_current_position(self) -> Optional[MemoryPoint]:
        """Return last added point (current agent position)."""
        return self.points[-1] if self.points else None
    
    def get_point_by_id(self, point_id: str) -> Optional[MemoryPoint]:
        """Find point by ID."""
        for point in self.points:
            if point.point_id == point_id:
                return point
        return None
    
    def find_nearby(self, point_id: str, max_neighbors: int = 10) -> List[MemoryPoint]:
        """Find nearby points using graph (O(k)) or fallback to linear search (O(N)).
        
        Args:
            point_id: ID of point to query
            max_neighbors: Maximum number of neighbors to return
            
        Returns:
            List of nearby MemoryPoint objects
        """
        if self.graph is not None:
            # O(k) graph search
            neighbor_ids = self.graph.get_neighbors(point_id, max_neighbors=max_neighbors)
            return [self.get_point_by_id(nid) for nid, _ in neighbor_ids if self.get_point_by_id(nid)]
        else:
            # O(N) fallback
            target = self.get_point_by_id(point_id)
            if not target:
                return []
            
            distances = []
            for p in self.points:
                if p.point_id != point_id:
                    dist = np.linalg.norm(p.embedding - target.embedding)
                    distances.append((p, dist))
            
            distances.sort(key=lambda x: x[1])
            return [p for p, _ in distances[:max_neighbors]]
    
    def apply_decay(self, decay_threshold: float, decay_rate: float) -> None:
        """Apply accessibility decay to unvisited points (T-P4-049 Phase 2).
        
        Args:
            decay_threshold: Time (seconds) after which point starts decaying
            decay_rate: Multiplier for accessibility (e.g., 0.95)
        """
        now = time.time()
        decayed_count = 0
        total_accessibility = 0.0
        
        for point in self.points:
            should_decay = False
            
            if point.last_visit is None:
                time_since_creation = now - point.timestamp
                if time_since_creation > decay_threshold:
                    should_decay = True
            else:
                time_since_visit = now - point.last_visit
                if time_since_visit > decay_threshold:
                    should_decay = True
            
            if should_decay:
                point.accessibility *= decay_rate
                # Clamp to [0, 1]
                point.accessibility = max(0.0, min(1.0, point.accessibility))
                decayed_count += 1
            
            total_accessibility += point.accessibility
        
        avg_accessibility = total_accessibility / len(self.points) if self.points else 0.0
        
        logger.info("internal_world.decay_applied", extra={
            "num_points_decayed": decayed_count,
            "avg_accessibility": round(avg_accessibility, 4),
            "total_points": len(self.points)
        })
    
    def get_accessible_points(self, threshold: float = 0.3) -> List[MemoryPoint]:
        """Return points with accessibility above threshold.
        
        Args:
            threshold: Minimum accessibility (default 0.3)
            
        Returns:
            List of accessible points
        """
        return [p for p in self.points if p.accessibility > threshold]
    
    def maybe_apply_decay(self, decay_every: int, decay_threshold: float, decay_rate: float) -> None:
        """Conditionally apply decay based on step counter.
        
        Args:
            decay_every: Apply decay every N steps
            decay_threshold: Time threshold for decay
            decay_rate: Decay multiplier
        """
        self._step_counter += 1
        if decay_every > 0 and self._step_counter % decay_every == 0:
            self.apply_decay(decay_threshold, decay_rate)
    
    def validate_consistency(self, max_gradient: float = 0.5) -> Dict[str, any]:
        """Validate terrain consistency (T-P4-050).
        
        Args:
            max_gradient: Maximum allowed height gradient
            
        Returns:
            Validation result dict
        """
        try:
            from .terrain_consistency import TerrainValidator
            
            points_data = []
            for point in self.points:
                points_data.append({
                    'x': point.x,
                    'y': point.y,
                    'z': point.z,
                    'embedding': point.embedding,
                    'accessibility': point.accessibility
                })
            
            validator = TerrainValidator(max_gradient=max_gradient)
            result = validator.validate_all(points_data)
            
            if not result['valid']:
                logger.warning("internal_world.consistency_violations", extra={
                    "total_violations": result['total_violations']
                })
            
            return result
        except Exception as e:
            logger.error(f"internal_world.consistency_check_error: {e}")
            return {"valid": True, "error": str(e)}


class SemanticWindow:
    """Dynamic contextual window for semantic space (T-P4-049 Phase 3)."""
    
    def __init__(self, base_radius: float = 5.0):
        self.base_radius = base_radius
        self.current_radius = base_radius
        self.center_point: Optional[MemoryPoint] = None
    
    def get_visible_points(self, trajectory: TrajectoryTracker, accessibility_threshold: float = 0.3) -> List[MemoryPoint]:
        """Return points within current_radius from center, filtered by accessibility."""
        if not self.center_point:
            return []
        
        visible = []
        cx, cy = self.center_point.x, self.center_point.y
        
        for point in trajectory.points:
            if point.accessibility < accessibility_threshold:
                continue
            
            distance = np.sqrt((point.x - cx)**2 + (point.y - cy)**2)
            if distance <= self.current_radius:
                visible.append(point)
        
        return visible
    
    def expand_towards(self, target_point: MemoryPoint, reason: str, expansion_rate: float = 0.5) -> None:
        """Expand window towards target if semantically close to boundary."""
        if not self.center_point:
            return
        
        old_radius = self.current_radius
        self.current_radius += expansion_rate
        
        logger.info("internal_world.window.expanded", extra={
            "old_radius": round(old_radius, 3),
            "new_radius": round(self.current_radius, 3),
            "reason": reason,
            "target_point_id": target_point.point_id
        })
    
    def contract(self, reason: str, rate: float = 0.08) -> None:
        """Contract window (min = base_radius * 0.5)."""
        old_radius = self.current_radius
        min_radius = self.base_radius * 0.5
        self.current_radius = max(min_radius, self.current_radius - rate)
        
        if abs(old_radius - self.current_radius) > 0.001:
            logger.info("internal_world.window.contracted", extra={
                "old_radius": round(old_radius, 3),
                "new_radius": round(self.current_radius, 3),
                "reason": reason
            })
    
    def update_center(self, new_center: MemoryPoint) -> None:
        """Move window center to new point."""
        self.center_point = new_center
    
    def maybe_expand_towards_boundary(self, trajectory: TrajectoryTracker, new_point: MemoryPoint, 
                                     similarity_threshold: float = 0.7, expansion_rate: float = 0.5) -> None:
        """Conditionally expand window if new point is semantically close to boundary.
        
        Args:
            trajectory: TrajectoryTracker instance
            new_point: Newly added point
            similarity_threshold: Cosine similarity threshold for expansion (default 0.7)
            expansion_rate: How much to expand (default 0.5)
        """
        if not self.center_point:
            return
        
        try:
            import numpy as np
            
            # Find points near boundary (distance close to current_radius)
            cx, cy = self.center_point.x, self.center_point.y
            boundary_points = []
            
            for point in trajectory.points:
                if point.accessibility < 0.3:  # Skip inaccessible
                    continue
                distance = np.sqrt((point.x - cx)**2 + (point.y - cy)**2)
                # Near boundary: within 10% of radius
                if abs(distance - self.current_radius) < (self.current_radius * 0.1):
                    boundary_points.append(point)
            
            if not boundary_points:
                return
            
            # Check semantic similarity between new_point and boundary points
            for bp in boundary_points:
                try:
                    # Cosine similarity
                    dot = np.dot(new_point.embedding, bp.embedding)
                    norm_new = np.linalg.norm(new_point.embedding)
                    norm_bp = np.linalg.norm(bp.embedding)
                    if norm_new == 0 or norm_bp == 0:
                        continue
                    similarity = dot / (norm_new * norm_bp)
                    
                    if similarity > similarity_threshold:
                        # Expand window
                        self.expand_towards(bp, reason='semantic_boundary', expansion_rate=expansion_rate)
                        return  # Expand once per call
                except Exception:
                    continue
        except Exception as e:
            logger.warning("internal_world.window.expand_check_error", extra={"error": str(e)})
    
    def maybe_contract_on_state(self, arousal: float, trust: float, intent: str) -> None:
        """Conditionally contract window based on internal state.
        
        Args:
            arousal: Current arousal level (0..1)
            trust: Current trust level (0..1)
            intent: Current intent classification
        """
        try:
            # Low arousal → contract
            if arousal < 0.3:
                self.contract(reason='low_arousal', rate=0.08)
                return
            
            # Low trust → contract
            if trust < 0.4:
                self.contract(reason='low_trust', rate=0.12)
                return
            
            # Threat intent → contract sharply
            if intent == 'threat':
                self.contract(reason='threat_response', rate=0.2)
                return
        except Exception as e:
            logger.warning("internal_world.window.contract_check_error", extra={"error": str(e)})
