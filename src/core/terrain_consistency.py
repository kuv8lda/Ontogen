"""Terrain Consistency Validator (T-P4-050)

Validates semantic terrain for consistency:
- Height gradient limits (no cliffs)
- Semantic coherence (similar topics = similar heights)
- Accessibility constraints
"""
import logging
from typing import List, Tuple, Optional, Dict
import numpy as np

logger = logging.getLogger(__name__)


class TerrainValidator:
    """Validates terrain consistency rules."""
    
    def __init__(self, max_gradient: float = 0.5, semantic_threshold: float = 0.8):
        """Initialize validator.
        
        Args:
            max_gradient: Maximum allowed height change per unit distance
            semantic_threshold: Cosine similarity threshold for semantic coherence
        """
        self.max_gradient = max_gradient
        self.semantic_threshold = semantic_threshold
    
    def validate_gradients(self, points: List[Tuple[float, float, float]]) -> Dict[str, any]:
        """Check for excessive height gradients (cliffs).
        
        Args:
            points: List of (x, y, z) tuples
            
        Returns:
            Dict with violations and stats
        """
        if len(points) < 2:
            return {"valid": True, "violations": []}
        
        violations = []
        max_found = 0.0
        
        for i in range(len(points) - 1):
            x1, y1, z1 = points[i]
            x2, y2, z2 = points[i + 1]
            
            distance = np.sqrt((x2 - x1)**2 + (y2 - y1)**2)
            if distance < 1e-6:
                continue
            
            gradient = abs(z2 - z1) / distance
            max_found = max(max_found, gradient)
            
            if gradient > self.max_gradient:
                violations.append({
                    "type": "gradient",
                    "index": i,
                    "gradient": gradient,
                    "distance": distance,
                    "height_delta": abs(z2 - z1)
                })
        
        return {
            "valid": len(violations) == 0,
            "violations": violations,
            "max_gradient": max_found,
            "threshold": self.max_gradient
        }
    
    def validate_semantic_coherence(self, points_with_embeddings: List[Tuple[float, float, float, np.ndarray]]) -> Dict[str, any]:
        """Check semantic coherence: similar embeddings should have similar heights.
        
        Args:
            points_with_embeddings: List of (x, y, z, embedding) tuples
            
        Returns:
            Dict with violations and stats
        """
        if len(points_with_embeddings) < 2:
            return {"valid": True, "violations": []}
        
        violations = []
        
        for i in range(len(points_with_embeddings)):
            for j in range(i + 1, len(points_with_embeddings)):
                x1, y1, z1, emb1 = points_with_embeddings[i]
                x2, y2, z2, emb2 = points_with_embeddings[j]
                
                # Cosine similarity
                dot = np.dot(emb1, emb2)
                norm1 = np.linalg.norm(emb1)
                norm2 = np.linalg.norm(emb2)
                
                if norm1 < 1e-6 or norm2 < 1e-6:
                    continue
                
                similarity = dot / (norm1 * norm2)
                
                # High semantic similarity but large height difference = violation
                if similarity > self.semantic_threshold:
                    height_diff = abs(z2 - z1)
                    if height_diff > 0.3:  # Threshold for height difference
                        violations.append({
                            "type": "semantic_coherence",
                            "indices": (i, j),
                            "similarity": similarity,
                            "height_diff": height_diff
                        })
        
        return {
            "valid": len(violations) == 0,
            "violations": violations,
            "semantic_threshold": self.semantic_threshold
        }
    
    def validate_accessibility(self, points: List[Tuple[float, float, float, float]]) -> Dict[str, any]:
        """Check accessibility constraints: low accessibility should correlate with isolation.
        
        Args:
            points: List of (x, y, z, accessibility) tuples
            
        Returns:
            Dict with violations and stats
        """
        if len(points) < 2:
            return {"valid": True, "violations": []}
        
        violations = []
        
        for i, (x, y, z, acc) in enumerate(points):
            if acc < 0.3:  # Low accessibility
                # Check if point is isolated (far from others)
                min_distance = float('inf')
                for j, (x2, y2, _, _) in enumerate(points):
                    if i == j:
                        continue
                    dist = np.sqrt((x2 - x)**2 + (y2 - y)**2)
                    min_distance = min(min_distance, dist)
                
                # Low accessibility but not isolated = violation
                if min_distance < 2.0:
                    violations.append({
                        "type": "accessibility",
                        "index": i,
                        "accessibility": acc,
                        "min_distance": min_distance
                    })
        
        return {
            "valid": len(violations) == 0,
            "violations": violations
        }
    
    def validate_all(self, points_with_data: List[Dict]) -> Dict[str, any]:
        """Run all validation checks.
        
        Args:
            points_with_data: List of dicts with keys: x, y, z, embedding, accessibility
            
        Returns:
            Combined validation results
        """
        xyz = [(p['x'], p['y'], p['z']) for p in points_with_data]
        xyz_emb = [(p['x'], p['y'], p['z'], p['embedding']) for p in points_with_data if 'embedding' in p]
        xyz_acc = [(p['x'], p['y'], p['z'], p.get('accessibility', 1.0)) for p in points_with_data]
        
        gradient_result = self.validate_gradients(xyz)
        semantic_result = self.validate_semantic_coherence(xyz_emb) if xyz_emb else {"valid": True, "violations": []}
        accessibility_result = self.validate_accessibility(xyz_acc)
        
        all_violations = (
            gradient_result['violations'] + 
            semantic_result['violations'] + 
            accessibility_result['violations']
        )
        
        result = {
            "valid": len(all_violations) == 0,
            "total_violations": len(all_violations),
            "gradient": gradient_result,
            "semantic": semantic_result,
            "accessibility": accessibility_result
        }
        
        if not result["valid"]:
            logger.warning("terrain_consistency.violations_detected", extra={
                "total": len(all_violations),
                "gradient": len(gradient_result['violations']),
                "semantic": len(semantic_result['violations']),
                "accessibility": len(accessibility_result['violations'])
            })
        
        return result


def detect_contradictions(points_with_data: List[Dict], max_gradient: float = 0.5) -> List[Dict]:
    """Detect terrain contradictions (convenience function).
    
    Args:
        points_with_data: List of point dicts
        max_gradient: Maximum allowed gradient
        
    Returns:
        List of violation dicts
    """
    validator = TerrainValidator(max_gradient=max_gradient)
    result = validator.validate_all(points_with_data)
    return result['gradient']['violations'] + result['semantic']['violations'] + result['accessibility']['violations']
