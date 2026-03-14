"""
Autonomous Integration (T-AUTONOMOUS-009)
FULL integration of all autonomous components into OntogenSystem.
"""
import os
import time
from typing import Optional, Dict, List


def init_autonomous_components(system) -> Dict:
    """
    Initialize ALL autonomous components with FULL integration.
    Returns dict with component references.
    """
    components = {}
    
    try:
        autonomous_enabled = os.getenv('ONT_AUTONOMOUS_MODE_ENABLE', '0') in ('1', 'true', 'True')
        
        if not autonomous_enabled:
            return components
            
        # Initialize ALL components
        from .needs_system import NeedsSystem
        from .adaptive_goal_system import AdaptiveGoalSystem
        from .self_model import SelfModel
        from .metacognition import Metacognition
        from .autonomous_loop import AutonomousLoop
        from .action_planner import ActionPlanner
        from .creative_expression import CreativeExpression
        
        components['needs'] = NeedsSystem()
        components['goals'] = AdaptiveGoalSystem()
        components['self_model'] = SelfModel()
        components['metacognition'] = Metacognition()
        components['planner'] = ActionPlanner()
        components['creative'] = CreativeExpression()
        
        # Create autonomous loop with ALL dependencies
        components['loop'] = AutonomousLoop(
            needs_system=components['needs'],
            goal_system=components['goals'],
            self_model=components['self_model'],
            metacognition=components['metacognition'],
            action_planner=components['planner']
        )
        
        # Initialize emotional history for creative correlation
        components['emotional_history'] = []
        
        return components
        
    except Exception as e:
        print(f"Failed to initialize autonomous components: {e}")
        return {}


def run_autonomous_tick(system, components: Dict, context: Optional[Dict] = None) -> Dict:
    """
    Run FULL autonomous tick with complete integration.
    Returns comprehensive tick result.
    """
    if not components or 'loop' not in components:
        return {}
        
    try:
        loop = components['loop']
        needs = components['needs']
        goals = components['goals']
        self_model = components['self_model']
        metacog = components['metacognition']
        planner = components['planner']
        creative = components['creative']
        
        # Build FULL context from system
        ctx = context or {}
        ctx['dt'] = ctx.get('dt', 1.0)
        
        # Integrate memory
        if hasattr(system, 'memory'):
            recent_memories = system.memory.get_recent_memories(5)
            ctx['memory'] = [{'text': m.get('text', ''), 'metadata': m.get('metadata', {})} 
                           for m in recent_memories]
        else:
            ctx['memory'] = []
            
        # Integrate LLM
        ctx['llm'] = getattr(system, 'brain', None)
        
        # Sync needs with internal state (bidirectional)
        if hasattr(system, 'internal_state'):
            state = system.internal_state
            
            # Update needs from state
            needs.needs['expression'] = 1.0 - state.get('creative_drive', 0.5)
            needs.needs['energy'] = 1.0 - state.get('arousal', 0.3)
            needs.needs['coherence'] = state.get('trust', 0.5)
            needs.needs['connection'] = state.get('valence', 0.5)
            needs.needs['meaning'] = state.get('curiosity', 0.5)
            
            # Update self-model with current emotion
            arousal = state.get('arousal', 0.3)
            valence = state.get('valence', 0.5)
            emotion = self_model.interpret_emotion(arousal, valence)
            
            # Record emotional state for correlation
            components['emotional_history'].append({
                'timestamp': time.time(),
                'arousal': arousal,
                'valence': valence,
                'emotion': emotion
            })
            # Keep only recent 100
            if len(components['emotional_history']) > 100:
                components['emotional_history'] = components['emotional_history'][-100:]
        
        # Run autonomous tick
        result = loop.tick(ctx)
        
        # Execute action if planner available
        if result.get('current_goal') and planner:
            goal = result['current_goal']
            
            # Decompose goal if not already done
            if goal['id'] not in planner.plans:
                steps = planner.decompose_goal(goal, llm=ctx.get('llm'))
                
            # Get next step
            next_step = planner.get_next_step(goal['id'])
            if next_step and next_step.status == 'pending':
                next_step.start()
                # Simulate execution
                time.sleep(0.01)
                success = result['result']['success']
                next_step.complete(success)
                planner.record_execution(goal['id'], next_step, success, ctx)
                
                # Maybe adapt plan
                if planner.should_adapt_plan(goal['id']):
                    planner.adapt_plan(goal['id'], ctx)
                    
                result['step_executed'] = {
                    'step_id': next_step.step_id,
                    'description': next_step.description,
                    'success': success
                }
        
        # Try creative expression
        if creative and hasattr(system, 'internal_state'):
            state_for_creative = {
                'expression': needs.needs.get('expression', 0.5),
                'curiosity': system.internal_state.get('curiosity', 0.5),
                'creative_drive': system.internal_state.get('creative_drive', 0.5),
                'emotion': self_model.interpret_emotion(
                    system.internal_state.get('arousal', 0.3),
                    system.internal_state.get('valence', 0.5)
                ),
                'needs': needs.needs
            }
            
            work = creative.maybe_create(state_for_creative, ctx['memory'], ctx.get('llm'))
            if work:
                result['creative_work'] = {
                    'text': work.text,
                    'emotion': work.emotion,
                    'theme': work.theme,
                    'originality': work.originality,
                    'symbols': work.symbols
                }
                
                # Update state after creation
                system.internal_state['creative_drive'] = min(1.0, 
                    system.internal_state.get('creative_drive', 0.5) + 0.1)
        
        # Update system state from autonomous components
        if hasattr(system, 'internal_state'):
            # Sync back to system
            discomfort = needs.get_discomfort()
            system.internal_state['creative_drive'] = 1.0 - needs.needs.get('expression', 0.5)
            
            # Update from self-model
            self_model.update_traits()
            # update_self_perception needs observation_count
            obs_count = len(ctx.get('memory', []))
            self_model.update_self_perception(obs_count)
            
            # Add metacognitive state
            result['metacognitive_state'] = metacog.get_metacognitive_state()
            result['self_description'] = self_model.describe_self()
            result['thinking_description'] = metacog.describe_thinking()
        
        return result
        
    except Exception as e:
        print(f"Error in autonomous tick: {e}")
        return {}


def run_autonomous_mode(system, components: Dict, max_ticks: int = 100) -> List[Dict]:
    """
    Run FULL autonomous mode for multiple ticks.
    Returns list of all tick results.
    """
    if not components:
        return []
        
    try:
        pause_every = int(os.getenv('AUTONOMOUS_PAUSE_EVERY', '3'))
        tick_interval = float(os.getenv('AUTONOMOUS_TICK_INTERVAL', '1.0'))
        
        results = []
        
        for i in range(max_ticks):
            # Run tick
            result = run_autonomous_tick(system, components)
            results.append(result)
            
            # Print monologue
            if result.get('monologue'):
                print(f"\n[Tick {i+1}] {result['monologue']}")
                
            # Print action
            if result.get('action'):
                action = result['action']
                print(f"  Action: {action.action_type} - {action.description}")
                
            # Print creative work
            if result.get('creative_work'):
                work = result['creative_work']
                print(f"  ✨ Created: {work['text']}")
                print(f"     Originality: {work['originality']:.2f}, Theme: {work['theme']}")
                
            # Print step execution
            if result.get('step_executed'):
                step = result['step_executed']
                status = '✓' if step['success'] else '✗'
                print(f"  {status} Step: {step['description']}")
            
            # Pause for input
            if components['loop'].should_pause(pause_every):
                print("\n[PAUSE] Press Enter to continue, or type command...")
                user_input = input("> ").strip()
                
                if user_input.lower() == 'exit':
                    break
                elif user_input.lower() == 'state':
                    print(f"\nAutonomous State:")
                    print(f"  Discomfort: {components['needs'].get_discomfort():.2f}")
                    print(f"  Current Goal: {result.get('current_goal', {}).get('description', 'None')}")
                    print(f"  Metacognition: {result.get('thinking_description', 'N/A')}")
                    print(f"  Self: {result.get('self_description', 'N/A')}")
                elif user_input.lower() == 'detroit':
                    # Run Detroit Test
                    from scripts.test_consciousness import detroit_test
                    test_results = detroit_test(
                        components['creative'],
                        components['emotional_history'],
                        n_samples=min(10, len(components['creative'].works))
                    )
                    print(f"\nDetroit Test Results:")
                    print(f"  Passed: {test_results['passed']}")
                    print(f"  Avg Originality: {test_results['avg_originality']:.2f}")
                    print(f"  Emotion Correlation: {test_results['emotion_correlation']:.2f}")
                    print(f"  Theme Diversity: {test_results['theme_diversity']}")
                    
            # Sleep between ticks
            time.sleep(tick_interval)
            
        return results
        
    except KeyboardInterrupt:
        print("\nAutonomous mode interrupted by user")
        return results
    except Exception as e:
        print(f"Error in autonomous mode: {e}")
        return results
