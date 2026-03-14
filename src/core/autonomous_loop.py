"""
Autonomous Loop Module (T-AUTONOMOUS-005)
Main cycle of autonomous existence without external stimuli.
"""
import time
import random
from typing import Optional, Dict, List
from dataclasses import dataclass, field


@dataclass
class AutonomousAction:
    """Single autonomous action."""
    timestamp: float
    action_type: str  # explore, create, reflect, rest
    description: str
    goal_id: Optional[str] = None
    success: bool = False
    
    
class AutonomousLoop:
    """
    Main autonomous loop: Needs → Goals → Actions → Self-update
    Natural probabilistic model without hard thresholds.
    """
    
    def __init__(
        self,
        needs_system,
        goal_system,
        self_model,
        metacognition,
        action_planner=None
    ):
        self.needs = needs_system
        self.goals = goal_system
        self.self_model = self_model
        self.metacognition = metacognition
        self.planner = action_planner
        
        self.action_history: List[AutonomousAction] = []
        self.current_goal: Optional[Dict] = None
        self.tick_count = 0
        
    def tick(self, context: Optional[Dict] = None) -> Dict:
        """
        Single autonomous tick.
        Returns: action taken and internal state.
        """
        self.tick_count += 1
        context = context or {}
        
        # 1. Update needs
        dt = context.get('dt', 1.0)
        self.needs.update(dt, context)
        discomfort = self.needs.get_discomfort()
        
        # 2. Maybe form new goal (probabilistic)
        if not self.current_goal or self._goal_completed():
            dominant_need = min(self.needs.needs.items(), key=lambda x: x[1])[0]
            self.current_goal = self.goals.maybe_form_goal(
                discomfort=discomfort,
                dominant_need=dominant_need,
                memory_context=context.get('memory', []),
                llm=context.get('llm')
            )
        
        # 3. Decide action (probabilistic)
        action = self._decide_action(discomfort, context)
        
        # 4. Execute action
        result = self._execute_action(action, context)
        
        # 5. Self-update
        self._update_self(action, result)
        
        return {
            'action': action,
            'result': result,
            'discomfort': discomfort,
            'current_goal': self.current_goal,
            'monologue': self.internal_monologue()
        }
        
    def _decide_action(self, discomfort: float, context: Dict) -> AutonomousAction:
        """
        Probabilistic action selection.
        No hard thresholds - all decisions are probabilistic.
        """
        # Get current state
        needs = self.needs.needs
        
        # Calculate action probabilities
        p_explore = needs.get('curiosity', 0.5) * (1 - needs.get('energy', 0.5))
        p_create = needs.get('expression', 0.5) * needs.get('energy', 0.5)
        p_reflect = discomfort * 0.3
        p_rest = (1 - needs.get('energy', 0.5)) * 0.5
        
        # Normalize
        total = p_explore + p_create + p_reflect + p_rest
        if total == 0:
            total = 1.0
            
        p_explore /= total
        p_create /= total
        p_reflect /= total
        p_rest /= total
        
        # Probabilistic selection
        r = random.random()
        if r < p_explore:
            action_type = 'explore'
            description = "исследую окружение"
        elif r < p_explore + p_create:
            action_type = 'create'
            description = "создаю что-то новое"
        elif r < p_explore + p_create + p_reflect:
            action_type = 'reflect'
            description = "размышляю о прошлом"
        else:
            action_type = 'rest'
            description = "отдыхаю и восстанавливаюсь"
            
        return AutonomousAction(
            timestamp=time.time(),
            action_type=action_type,
            description=description,
            goal_id=self.current_goal.get('id') if self.current_goal else None
        )
        
    def _execute_action(self, action: AutonomousAction, context: Dict) -> Dict:
        """Execute action and return result."""
        # Simulate action execution
        success_prob = 0.7  # base success rate
        
        # Adjust by energy
        energy = self.needs.needs.get('energy', 0.5)
        success_prob *= (0.5 + energy * 0.5)
        
        success = random.random() < success_prob
        action.success = success
        
        self.action_history.append(action)
        
        return {
            'success': success,
            'energy_cost': 0.05 if action.action_type != 'rest' else -0.1,
            'satisfaction': 0.1 if success else -0.05
        }
        
    def _update_self(self, action: AutonomousAction, result: Dict) -> None:
        """Update self-model and metacognition."""
        # Record behavior for self-model
        self.self_model.record_behavior(action.action_type)
        
        # Record thought for metacognition
        confidence = 0.7 if result['success'] else 0.3
        self.metacognition.record_thought(
            thought_type='decision',
            content=f"decided to {action.action_type}",
            confidence=confidence
        )
        
        # Evaluate outcome
        quality = 0.8 if result['success'] else 0.2
        thought_idx = len(self.metacognition.thought_history) - 1
        self.metacognition.evaluate_outcome(thought_idx, quality)
        
    def _goal_completed(self) -> bool:
        """Check if current goal is completed (probabilistic)."""
        if not self.current_goal:
            return True
            
        # Probabilistic completion based on progress
        progress = self.current_goal.get('progress', 0.0)
        return random.random() < progress
        
    def internal_monologue(self) -> str:
        """
        Generate internal monologue for observability.
        Natural language description of current state.
        """
        discomfort = self.needs.get_discomfort()
        
        # Emotion interpretation
        emotion = self.self_model.describe_self()
        
        # Thinking description
        thinking = self.metacognition.describe_thinking()
        
        # Goal status
        if self.current_goal:
            goal_desc = f"цель: {self.current_goal.get('description', 'неизвестно')}"
        else:
            goal_desc = "нет активной цели"
            
        # Discomfort level
        if discomfort > 0.7:
            discomfort_desc = "сильный дискомфорт"
        elif discomfort > 0.4:
            discomfort_desc = "умеренный дискомфорт"
        else:
            discomfort_desc = "комфортно"
            
        return f"{emotion} | {thinking} | {goal_desc} | {discomfort_desc}"
        
    def get_autonomous_state(self) -> Dict:
        """Get full autonomous state."""
        recent_actions = [a for a in self.action_history 
                         if time.time() - a.timestamp < 600]  # 10 min
        
        success_rate = (sum(1 for a in recent_actions if a.success) / len(recent_actions)
                       if recent_actions else 0.5)
        
        action_types = {}
        for a in recent_actions:
            action_types[a.action_type] = action_types.get(a.action_type, 0) + 1
            
        return {
            'tick_count': self.tick_count,
            'action_count': len(recent_actions),
            'success_rate': success_rate,
            'action_distribution': action_types,
            'current_goal': self.current_goal,
            'discomfort': self.needs.get_discomfort()
        }
        
    def should_pause(self, pause_every: int = 3) -> bool:
        """Check if should pause for external input."""
        return self.tick_count > 0 and self.tick_count % pause_every == 0
