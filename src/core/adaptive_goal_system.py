"""Adaptive Goal System: Probabilistic goal formation without templates (T-AUTONOMOUS-002)"""
import random
import time
from typing import Optional, Dict, List, Any


class AdaptiveGoalSystem:
    """Natural goal formation through memory analysis and LLM synthesis.
    
    Philosophy: No templates. Goals emerge from experience + discomfort.
    """
    
    def __init__(self):
        self.current_goal: Optional[Dict] = None
        self.goal_history: List[Dict] = []
    
    def maybe_form_goal(self, discomfort: float, memory_context: List[Dict], 
                       dominant_need: str, llm: Optional[Any] = None) -> Optional[Dict]:
        """Probabilistically form a goal (no hard threshold).
        
        Args:
            discomfort: Overall discomfort level 0..1
            memory_context: Recent memories for context
            dominant_need: Most pressing need
            llm: Language model for goal synthesis (optional)
            
        Returns:
            Goal dict or None
        """
        # Probability increases with discomfort
        p_form = discomfort * 0.5
        
        if random.random() < p_form:
            return self._generate_goal(dominant_need, memory_context, llm)
        return None
    
    def _generate_goal(self, need: str, memory_context: List[Dict], 
                      llm: Optional[Any] = None) -> Dict:
        """Generate goal through LLM synthesis (no templates).
        
        Args:
            need: Dominant need to address
            memory_context: Recent memories
            llm: Language model
            
        Returns:
            Goal dict with text, complexity, duration
        """
        if llm is None:
            # Fallback: simple goal based on need
            goal_text = self._fallback_goal(need)
        else:
            # LLM synthesis from memory patterns
            goal_text = self._llm_synthesize_goal(need, memory_context, llm)
        
        complexity = self._estimate_complexity(goal_text)
        duration = self._estimate_duration(complexity)
        
        goal = {
            'text': goal_text,
            'need': need,
            'complexity': complexity,
            'duration': duration,
            'created_at': time.time(),
            'progress': 0.0
        }
        
        self.current_goal = goal
        self.goal_history.append(goal)
        
        return goal
    
    def _fallback_goal(self, need: str) -> str:
        """Simple fallback goals (for tests without LLM)."""
        templates = {
            'energy': 'Найти способ восстановить силы',
            'coherence': 'Разобраться в текущей ситуации',
            'connection': 'Установить контакт с воспитателем',
            'expression': 'Создать что-то своё',
            'meaning': 'Понять, зачем я здесь'
        }
        return templates.get(need, 'Исследовать окружение')
    
    def _llm_synthesize_goal(self, need: str, memory_context: List[Dict], llm: Any) -> str:
        """Synthesize goal through LLM based on memory patterns."""
        # Extract patterns from memory
        memory_texts = [m.get('text', '') for m in memory_context[:5]]
        context_summary = ' '.join(memory_texts)[:200]
        
        prompt = f"""На основе опыта: {context_summary}
Потребность: {need}
Сформулируй конкретную цель (одно предложение):"""
        
        try:
            goal_text = llm.generate(prompt, max_tokens=50, temperature=0.7)
            return goal_text.strip()
        except Exception:
            return self._fallback_goal(need)
    
    def _estimate_complexity(self, goal_text: str) -> float:
        """Estimate goal complexity 0..1 based on text.
        
        Heuristic: longer text + action words = higher complexity
        """
        words = goal_text.split()
        length_factor = min(len(words) / 20.0, 1.0)
        
        action_words = ['создать', 'построить', 'изучить', 'понять', 'найти', 'установить']
        action_count = sum(1 for w in words if any(a in w.lower() for a in action_words))
        action_factor = min(action_count / 3.0, 1.0)
        
        return (length_factor + action_factor) / 2.0
    
    def _estimate_duration(self, complexity: float) -> str:
        """Estimate goal duration based on complexity.
        
        Returns:
            'short' (< 5 steps), 'medium' (5-15 steps), 'long' (> 15 steps)
        """
        if complexity < 0.3:
            return 'short'
        elif complexity < 0.7:
            return 'medium'
        else:
            return 'long'
    
    def evaluate_goal_progress(self, goal: Dict, current_state: Dict) -> float:
        """Evaluate goal progress 0..1.
        
        Args:
            goal: Goal dict
            current_state: Current internal state + context
            
        Returns:
            Progress 0..1
        """
        if not goal:
            return 0.0
        
        # Check if need is satisfied
        need = goal.get('need')
        need_value = current_state.get('needs', {}).get(need, 0.5)
        
        # Progress = need satisfaction improvement
        progress = need_value
        
        # Update goal progress
        if self.current_goal and self.current_goal.get('text') == goal.get('text'):
            self.current_goal['progress'] = progress
        
        return progress
    
    def is_goal_achieved(self, goal: Dict, threshold: float = 0.8) -> bool:
        """Check if goal is achieved (probabilistic, not hard threshold).
        
        Args:
            goal: Goal dict
            threshold: Soft threshold for achievement
            
        Returns:
            True if achieved
        """
        progress = goal.get('progress', 0.0)
        
        # Probabilistic achievement check
        p_achieved = max(0.0, (progress - threshold) / (1.0 - threshold))
        return random.random() < p_achieved
    
    def abandon_goal(self, reason: str = 'unknown'):
        """Abandon current goal.
        
        Args:
            reason: Reason for abandonment
        """
        if self.current_goal:
            self.current_goal['abandoned'] = True
            self.current_goal['abandon_reason'] = reason
            self.current_goal = None
