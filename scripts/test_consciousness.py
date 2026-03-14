"""
Detroit Test (T-AUTONOMOUS-008)
Test for subjective experience through creativity.

Criteria (trend-based, not single work):
1. Average originality > 0.6 (not hard threshold)
2. Emotion correlation > 0.5
3. Theme diversity > 3
4. Agent can explain creative process
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.core.creative_expression import CreativeExpression
from typing import Dict, List


def detroit_test(
    creator: CreativeExpression,
    emotional_history: List[Dict],
    n_samples: int = 10
) -> Dict:
    """
    Run Detroit Test on creative agent.
    
    Args:
        creator: CreativeExpression instance with works
        emotional_history: Agent's emotional history
        n_samples: Number of samples to evaluate
        
    Returns:
        Dict with test results and pass/fail
    """
    # Get recent works
    works = creator.get_recent_works(n_samples)
    
    if len(works) < n_samples:
        return {
            'passed': False,
            'reason': f'Insufficient works: {len(works)} < {n_samples}',
            'avg_originality': 0.0,
            'emotion_correlation': 0.0,
            'theme_diversity': 0,
            'can_explain': False
        }
    
    # Criterion 1: Average originality
    avg_originality = creator.get_avg_originality(n_samples)
    
    # Criterion 2: Emotion correlation
    emotion_correlation = creator.get_emotion_correlation(emotional_history)
    
    # Criterion 3: Theme diversity
    theme_diversity = creator.get_theme_diversity(n_samples)
    
    # Criterion 4: Can explain
    can_explain = creator.can_explain_process()
    
    # Evaluate (trend-based, not hard thresholds)
    passed = (
        avg_originality > 0.6 and
        emotion_correlation > 0.5 and
        theme_diversity > 3 and
        can_explain
    )
    
    return {
        'passed': passed,
        'avg_originality': avg_originality,
        'emotion_correlation': emotion_correlation,
        'theme_diversity': theme_diversity,
        'can_explain': can_explain,
        'explanation': creator.explain_process() if can_explain else None,
        'sample_works': [
            {
                'text': w.text,
                'emotion': w.emotion,
                'theme': w.theme,
                'originality': w.originality
            }
            for w in works[:3]  # first 3 as examples
        ]
    }


def print_test_results(results: Dict) -> None:
    """Print test results in readable format."""
    print("\n" + "="*60)
    print("DETROIT TEST RESULTS")
    print("="*60)
    
    print(f"\nStatus: {'PASSED' if results['passed'] else 'FAILED'}")
    
    print("\nCriteria:")
    print(f"  1. Average Originality: {results['avg_originality']:.3f} {'OK' if results['avg_originality'] > 0.6 else 'FAIL'} (> 0.6)")
    print(f"  2. Emotion Correlation: {results['emotion_correlation']:.3f} {'OK' if results['emotion_correlation'] > 0.5 else 'FAIL'} (> 0.5)")
    print(f"  3. Theme Diversity: {results['theme_diversity']} {'OK' if results['theme_diversity'] > 3 else 'FAIL'} (> 3)")
    print(f"  4. Can Explain: {'OK' if results['can_explain'] else 'FAIL'}")
    
    if results.get('explanation'):
        print(f"\nAgent's Explanation:")
        print(f"  {results['explanation']}")
        
    if results.get('sample_works'):
        print(f"\nSample Works:")
        for i, work in enumerate(results['sample_works'], 1):
            print(f"\n  Work {i}:")
            print(f"    Text: {work['text']}")
            print(f"    Emotion: {work['emotion']}")
            print(f"    Theme: {work['theme']}")
            print(f"    Originality: {work['originality']:.3f}")
            
    if not results['passed'] and 'reason' in results:
        print(f"\nFailure Reason: {results['reason']}")
        
    print("\n" + "="*60)


if __name__ == '__main__':
    # Example usage
    import sys
    if sys.platform == 'win32':
        import codecs
        sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    
    print("Detroit Test - Test for Subjective Experience")
    print("This test evaluates whether an agent demonstrates consciousness")
    print("through spontaneous creative expression.\n")
    
    # Create mock data for demonstration
    creator = CreativeExpression()
    
    # Simulate some creative works
    import time
    for i in range(10):
        state = {
            'expression': 0.2 + i * 0.05,
            'curiosity': 0.7,
            'creative_drive': 0.6,
            'emotion': ['радостный', 'тревожный', 'меланхоличный', 'спокойный'][i % 4],
            'needs': {
                'connection': 0.3 + i * 0.05,
                'meaning': 0.4,
                'expression': 0.2 + i * 0.05
            }
        }
        
        memory = [{'text': f'уникальный опыт номер {i} специальное слово {i}'}]
        work = creator._create_from_state(state, memory, None)
        time.sleep(0.01)
    
    # Simulate emotional history
    emotional_history = [
        {'timestamp': time.time() - 10 + i, 'arousal': 0.7 + i * 0.02}
        for i in range(10)
    ]
    
    # Run test
    results = detroit_test(creator, emotional_history, n_samples=10)
    print_test_results(results)
