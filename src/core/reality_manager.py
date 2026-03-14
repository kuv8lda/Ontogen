"""Reality Manager: Alternative realities and branching (T-P4-049 Phase 5.2)"""
import logging
from typing import Dict, Optional, List
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class BranchInfo:
    """Information about a reality branch."""
    branch_id: str
    point_id: str
    parent_branch: str
    response: str
    timestamp: float


class ConsistencyValidator:
    """Validates consistency when switching between branches."""
    
    def validate_branch_switch(self, from_branch: str, to_branch: str, 
                               branches: Dict[str, BranchInfo]) -> tuple[bool, str]:
        """Validate if branch switch is safe.
        
        Args:
            from_branch: Current branch ID
            to_branch: Target branch ID
            branches: All available branches
            
        Returns:
            (is_valid, reason)
        """
        if from_branch == to_branch:
            return (False, "same_branch")
        
        if to_branch not in branches:
            return (False, "target_branch_not_found")
        
        # Check if branches share common history
        from_info = branches.get(from_branch)
        to_info = branches.get(to_branch)
        
        if from_info and to_info:
            # Branches from same point are compatible
            if from_info.point_id == to_info.point_id:
                return (True, "compatible_branches")
        
        return (True, "switch_allowed")
    
    def has_conflicting_memories(self, branch_a: str, branch_b: str) -> bool:
        """Check if two branches have conflicting memories.
        
        Args:
            branch_a: First branch ID
            branch_b: Second branch ID
            
        Returns:
            True if branches conflict
        """
        # Simplified: branches from different points may conflict
        # Full implementation would check actual memory content
        return branch_a != branch_b and not (branch_a == "main" or branch_b == "main")


class RealityManager:
    """Manages alternative reality branches."""
    
    MAX_BRANCHES_PER_POINT = 3
    
    def __init__(self):
        self.current_branch = "main"
        self.branches: Dict[str, BranchInfo] = {}
        self.point_branches: Dict[str, List[str]] = {}  # point_id -> [branch_ids]
        self.validator = ConsistencyValidator()
    
    def create_branch(self, point_id: str, new_response: str, timestamp: float) -> Optional[str]:
        """Create alternative branch at point.
        
        Args:
            point_id: Memory point ID
            new_response: Alternative response text
            timestamp: Creation timestamp
            
        Returns:
            branch_id or None if limit reached
        """
        # Check branch limit
        existing = self.point_branches.get(point_id, [])
        if len(existing) >= self.MAX_BRANCHES_PER_POINT:
            logger.warning("reality_manager.branch_limit_reached", extra={
                "point_id": point_id,
                "max_branches": self.MAX_BRANCHES_PER_POINT
            })
            return None
        
        # Create branch ID
        branch_num = len(existing) + 1
        branch_id = f"{point_id}_alt{branch_num}"
        
        # Store branch info
        branch_info = BranchInfo(
            branch_id=branch_id,
            point_id=point_id,
            parent_branch=self.current_branch,
            response=new_response[:200],  # Truncate
            timestamp=timestamp
        )
        self.branches[branch_id] = branch_info
        
        # Update point branches
        if point_id not in self.point_branches:
            self.point_branches[point_id] = []
        self.point_branches[point_id].append(branch_id)
        
        logger.info("internal_world.branch_created", extra={
            "point_id": point_id,
            "branch_id": branch_id,
            "response_preview": new_response[:50]
        })
        
        return branch_id
    
    def switch_branch(self, branch_id: str) -> bool:
        """Switch to alternative branch.
        
        Args:
            branch_id: Target branch ID
            
        Returns:
            True if switch successful
        """
        # Validate switch
        is_valid, reason = self.validator.validate_branch_switch(
            self.current_branch, branch_id, self.branches
        )
        
        if not is_valid:
            logger.warning("internal_world.branch_switch_failed", extra={
                "from_branch": self.current_branch,
                "to_branch": branch_id,
                "reason": reason
            })
            return False
        
        # Perform switch
        old_branch = self.current_branch
        self.current_branch = branch_id
        
        logger.info("internal_world.branch_switched", extra={
            "from_branch": old_branch,
            "to_branch": branch_id,
            "validation_result": reason
        })
        
        return True
    
    def should_show_alternatives(self, point_id: str, internal_state: Dict[str, float]) -> bool:
        """Check if alternatives should be shown.
        
        Triggers:
        - curiosity > 0.7 AND trust < 0.4 AND visit_count > 3
        
        Args:
            point_id: Memory point ID
            internal_state: Agent's internal state
            
        Returns:
            True if alternatives should be shown
        """
        # Check if point has alternatives
        alternatives = self.point_branches.get(point_id, [])
        if not alternatives:
            return False
        
        # Check trigger conditions
        curiosity = internal_state.get("curiosity", 0.0)
        trust = internal_state.get("trust", 0.5)
        
        # Note: visit_count should be checked by caller
        if curiosity > 0.7 and trust < 0.4:
            logger.info("internal_world.alternatives_shown", extra={
                "point_id": point_id,
                "trigger_reason": "high_curiosity_low_trust",
                "num_alternatives": len(alternatives)
            })
            return True
        
        return False
    
    def revisit_point(self, point_id: str, internal_state: Dict[str, float]) -> Dict:
        """Get information about point revisit.
        
        Args:
            point_id: Memory point ID
            internal_state: Agent's internal state
            
        Returns:
            Dict with current, alternatives, can_switch
        """
        alternatives = self.point_branches.get(point_id, [])
        show_alternatives = self.should_show_alternatives(point_id, internal_state)
        
        return {
            "current": self.current_branch,
            "alternatives": alternatives if show_alternatives else [],
            "can_switch": len(alternatives) > 0,
            "num_alternatives": len(alternatives)
        }
    
    def get_branch_info(self, branch_id: str) -> Optional[BranchInfo]:
        """Get information about branch.
        
        Args:
            branch_id: Branch ID
            
        Returns:
            BranchInfo or None
        """
        return self.branches.get(branch_id)
