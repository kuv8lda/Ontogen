"""
Action Planning Module (T-AUTONOMOUS-006)
Decompose goals into actionable steps.
"""
import time
import random
from typing import List, Dict, Optional
from dataclasses import dataclass, field


@dataclass
class ActionStep:
    """Single step in action plan."""
    step_id: str
    description: str
    estimated_duration: float  # seconds
    status: str = 'pending'  # pending, in_progress, completed, failed
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    
    def start(self) -> None:
        """Mark step as started."""
        self.status = 'in_progress'
        self.started_at = time.time()
        
    def complete(self, success: bool = True) -> None:
        """Mark step as completed or failed."""
        self.status = 'completed' if success else 'failed'
        self.completed_at = time.time()
        
    def actual_duration(self) -> Optional[float]:
        """Get actual duration if completed."""
        if self.started_at and self.completed_at:
            return self.completed_at - self.started_at
        return None


class ActionPlanner:
    """
    Decompose goals into steps and track execution.
    Natural probabilistic model without hard thresholds.
    """
    
    def __init__(self):
        self.plans: Dict[str, List[ActionStep]] = {}
        self.execution_history: List[Dict] = []
        
    def decompose_goal(
        self,
        goal: Dict,
        llm=None,
        max_steps: int = 5
    ) -> List[ActionStep]:
        """
        Decompose goal into actionable steps.
        Uses LLM if available, fallback to rule-based.
        """
        goal_id = goal.get('id', 'unknown')
        goal_desc = goal.get('description', '')
        complexity = goal.get('complexity', 0.5)
        
        # Number of steps based on complexity (probabilistic)
        num_steps = max(2, min(max_steps, int(complexity * max_steps) + random.randint(0, 2)))
        
        if llm:
            steps = self._decompose_with_llm(goal_desc, num_steps, llm)
        else:
            steps = self._decompose_rule_based(goal_desc, num_steps, complexity)
            
        self.plans[goal_id] = steps
        return steps
        
    def _decompose_with_llm(
        self,
        goal_desc: str,
        num_steps: int,
        llm
    ) -> List[ActionStep]:
        """Decompose using LLM (stub for now)."""
        # TODO: Implement LLM-based decomposition
        return self._decompose_rule_based(goal_desc, num_steps, 0.5)
        
    def _decompose_rule_based(
        self,
        goal_desc: str,
        num_steps: int,
        complexity: float
    ) -> List[ActionStep]:
        """Rule-based decomposition fallback."""
        steps = []
        
        # Generic step templates
        templates = [
            "подготовить необходимое",
            "начать выполнение",
            "проверить промежуточный результат",
            "завершить основную часть",
            "проверить финальный результат"
        ]
        
        for i in range(num_steps):
            template = templates[min(i, len(templates) - 1)]
            
            step = ActionStep(
                step_id=f"step_{i+1}",
                description=f"{template} для '{goal_desc}'",
                estimated_duration=self._estimate_duration(complexity, i, num_steps)
            )
            steps.append(step)
            
        return steps
        
    def _estimate_duration(
        self,
        complexity: float,
        step_index: int,
        total_steps: int
    ) -> float:
        """
        Estimate step duration.
        Returns: seconds (probabilistic, not deterministic).
        """
        # Base duration scales with complexity
        base = 10.0 + complexity * 40.0  # 10-50 seconds
        
        # Middle steps typically longer
        position_factor = 1.0 + 0.5 * (1.0 - abs(step_index - total_steps / 2) / (total_steps / 2))
        
        # Add randomness (±30%)
        randomness = random.uniform(0.7, 1.3)
        
        return base * position_factor * randomness
        
    def get_next_step(self, goal_id: str) -> Optional[ActionStep]:
        """Get next pending step for goal."""
        if goal_id not in self.plans:
            return None
            
        for step in self.plans[goal_id]:
            if step.status == 'pending':
                return step
        return None
        
    def get_current_step(self, goal_id: str) -> Optional[ActionStep]:
        """Get currently in-progress step."""
        if goal_id not in self.plans:
            return None
            
        for step in self.plans[goal_id]:
            if step.status == 'in_progress':
                return step
        return None
        
    def get_plan_progress(self, goal_id: str) -> float:
        """
        Get plan completion progress.
        Returns: 0..1
        """
        if goal_id not in self.plans:
            return 0.0
            
        steps = self.plans[goal_id]
        if not steps:
            return 0.0
            
        completed = sum(1 for s in steps if s.status == 'completed')
        return completed / len(steps)
        
    def should_adapt_plan(self, goal_id: str) -> bool:
        """
        Probabilistic decision to adapt plan.
        Higher probability when:
        - Many failed steps
        - Actual durations >> estimated
        """
        if goal_id not in self.plans:
            return False
            
        steps = self.plans[goal_id]
        completed_steps = [s for s in steps if s.status in ('completed', 'failed')]
        
        if not completed_steps:
            return False
            
        # Calculate failure rate
        failed = sum(1 for s in completed_steps if s.status == 'failed')
        failure_rate = failed / len(completed_steps)
        
        # Calculate duration overrun
        overruns = []
        for step in completed_steps:
            actual = step.actual_duration()
            if actual and step.estimated_duration > 0:
                overrun = actual / step.estimated_duration
                if overrun > 1.0:
                    overruns.append(overrun)
                    
        avg_overrun = sum(overruns) / len(overruns) if overruns else 1.0
        
        # Probabilistic decision
        p_adapt = failure_rate * 0.5 + max(0, (avg_overrun - 1.0)) * 0.3
        p_adapt = min(1.0, p_adapt)
        
        return random.random() < p_adapt
        
    def adapt_plan(self, goal_id: str, context: Dict) -> List[ActionStep]:
        """
        Adapt plan based on execution results.
        Adds steps, adjusts durations, or changes approach.
        """
        if goal_id not in self.plans:
            return []
            
        old_steps = self.plans[goal_id]
        remaining = [s for s in old_steps if s.status == 'pending']
        
        # Adjust estimated durations based on actual performance
        for step in remaining:
            # Increase estimates if we've been overrunning
            step.estimated_duration *= 1.2
            
        # Maybe add recovery step after failures
        failed_steps = [s for s in old_steps if s.status == 'failed']
        if failed_steps and random.random() < 0.5:
            recovery_step = ActionStep(
                step_id=f"recovery_{len(old_steps)}",
                description=f"восстановиться после неудачи",
                estimated_duration=20.0
            )
            remaining.insert(0, recovery_step)
            
        self.plans[goal_id] = remaining
        return remaining
        
    def record_execution(
        self,
        goal_id: str,
        step: ActionStep,
        success: bool,
        context: Dict
    ) -> None:
        """Record step execution for learning."""
        record = {
            'timestamp': time.time(),
            'goal_id': goal_id,
            'step_id': step.step_id,
            'success': success,
            'estimated_duration': step.estimated_duration,
            'actual_duration': step.actual_duration(),
            'context': context
        }
        self.execution_history.append(record)
        
    def get_execution_stats(self) -> Dict:
        """Get execution statistics."""
        if not self.execution_history:
            return {
                'total_executions': 0,
                'success_rate': 0.5,
                'avg_duration_accuracy': 1.0
            }
            
        total = len(self.execution_history)
        successes = sum(1 for r in self.execution_history if r['success'])
        
        # Duration accuracy
        accuracies = []
        for r in self.execution_history:
            if r['actual_duration'] and r['estimated_duration'] > 0:
                accuracy = min(r['actual_duration'], r['estimated_duration']) / max(r['actual_duration'], r['estimated_duration'])
                accuracies.append(accuracy)
                
        avg_accuracy = sum(accuracies) / len(accuracies) if accuracies else 1.0
        
        return {
            'total_executions': total,
            'success_rate': successes / total,
            'avg_duration_accuracy': avg_accuracy
        }
