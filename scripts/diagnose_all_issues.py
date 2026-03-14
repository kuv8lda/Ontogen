#!/usr/bin/env python3
"""Comprehensive diagnostic script for all identified issues.

Analyzes logs for:
- H1: Dialogue continuation (model hallucinating conversations)
- H2: Dynamics broken (trust/curiosity/arousal incorrect behavior)
- H3: Surprise system (logprobs computed but lost)

Generates detailed report with statistics, correlations, and recommendations.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import json
import re
from collections import defaultdict, Counter
from typing import Dict, List, Tuple
import statistics

def parse_log_line(line: str) -> Dict:
    """Parse JSON log line."""
    try:
        return json.loads(line)
    except:
        return {}

def analyze_dialogue_continuations(log_path: Path) -> Dict:
    """Analyze H1: Dialogue continuation issue."""
    results = {
        'total_generations': 0,
        'continuation_count': 0,
        'continuation_rate': 0.0,
        'types': Counter(),
        'truncated_chars': [],
        'temperature_correlation': []
    }
    
    with open(log_path, 'r', encoding='utf-8') as f:
        for line in f:
            data = parse_log_line(line)
            
            if data.get('msg') == 'model.dialogue_continuation':
                results['continuation_count'] += 1
                results['total_generations'] = data.get('total_generations', 0)
                results['types'][data.get('type', 'unknown')] += 1
                results['truncated_chars'].append(data.get('truncated_chars', 0))
                results['continuation_rate'] = data.get('rate', 0.0)
            
            # Correlate with temperature
            if data.get('event') == 'metrics.generation.detail':
                temp = data.get('gen_params', {}).get('temperature')
                if temp:
                    results['temperature_correlation'].append(temp)
    
    return results

def analyze_dynamics_issues(log_path: Path) -> Dict:
    """Analyze H2: Dynamics system issues."""
    results = {
        'trust_on_praise': [],
        'curiosity_stuck': [],
        'arousal_vs_novelty': [],
        'issues_found': []
    }
    
    with open(log_path, 'r', encoding='utf-8') as f:
        for line in f:
            data = parse_log_line(line)
            
            if data.get('event') == 'dynamics.state_transition':
                intent = data.get('intent')
                novelty = data.get('novelty', 0)
                before = data.get('state_before', {})
                after = data.get('state_after', {})
                
                # Check trust on praise
                if intent == 'praise':
                    trust_before = before.get('trust', 0)
                    trust_after = after.get('trust', 0)
                    trust_delta = trust_after - trust_before
                    results['trust_on_praise'].append({
                        'before': trust_before,
                        'after': trust_after,
                        'delta': trust_delta
                    })
                    if trust_delta < 0:
                        results['issues_found'].append(f"Trust DECREASED on praise: {trust_delta:.4f}")
                
                # Check curiosity stuck at 1.0
                curiosity = after.get('curiosity', 0)
                if curiosity >= 1.0:
                    results['curiosity_stuck'].append(curiosity)
                
                # Check arousal vs novelty
                arousal_before = before.get('arousal', 0)
                arousal_after = after.get('arousal', 0)
                arousal_delta = arousal_after - arousal_before
                
                if novelty > 0.7 and arousal_delta < 0:
                    results['arousal_vs_novelty'].append({
                        'novelty': novelty,
                        'arousal_before': arousal_before,
                        'arousal_after': arousal_after,
                        'delta': arousal_delta
                    })
                    results['issues_found'].append(
                        f"Arousal DECREASED ({arousal_delta:.4f}) despite high novelty ({novelty:.4f})"
                    )
    
    return results

def analyze_surprise_loss(log_path: Path) -> Dict:
    """Analyze H3: Surprise computation vs usage."""
    results = {
        'computed': [],
        'used': [],
        'loss_events': [],
        'logprobs_extracted': 0,
        'logprobs_missing': 0,
        'heuristic_fallback': 0
    }
    
    current_step = None
    computed_surprise = None
    
    with open(log_path, 'r', encoding='utf-8') as f:
        for line in f:
            data = parse_log_line(line)
            
            # Track step
            if 'step_id' in data:
                if current_step != data['step_id']:
                    current_step = data['step_id']
                    computed_surprise = None
            
            # Surprise computed in backend
            if data.get('msg') == 'surprise.computed':
                computed_surprise = data.get('value')
                results['computed'].append({
                    'step': current_step,
                    'value': computed_surprise,
                    'source': data.get('source'),
                    'logprobs_count': data.get('logprobs_count', 0)
                })
                results['logprobs_extracted'] += 1
            
            # Logprobs extraction
            if data.get('msg') == 'surprise.logprobs.extracted':
                results['logprobs_extracted'] += 1
            
            if data.get('msg') == 'surprise.logprobs.not_found':
                results['logprobs_missing'] += 1
            
            # Surprise used in dynamics
            if data.get('event') == 'dynamics.state_transition':
                used_surprise = data.get('surprise')
                results['used'].append({
                    'step': current_step,
                    'value': used_surprise
                })
                
                # Check for loss
                if computed_surprise is not None and used_surprise != computed_surprise:
                    loss = abs(computed_surprise - used_surprise)
                    results['loss_events'].append({
                        'step': current_step,
                        'computed': computed_surprise,
                        'used': used_surprise,
                        'loss': loss,
                        'loss_pct': (loss / computed_surprise * 100) if computed_surprise else 0
                    })
            
            # Heuristic fallback
            if data.get('surprise_source') == 'heuristic_char_len':
                results['heuristic_fallback'] += 1
    
    return results

def generate_report(h1: Dict, h2: Dict, h3: Dict) -> str:
    """Generate comprehensive diagnostic report."""
    report = []
    report.append("=" * 80)
    report.append("ONTOGEN COMPREHENSIVE DIAGNOSTIC REPORT")
    report.append("=" * 80)
    report.append("")
    
    # H1: Dialogue Continuation
    report.append("H1: DIALOGUE CONTINUATION ANALYSIS")
    report.append("-" * 80)
    report.append(f"Total generations: {h1['total_generations']}")
    report.append(f"Continuations detected: {h1['continuation_count']}")
    report.append(f"Continuation rate: {h1['continuation_rate']:.1%}")
    report.append(f"\nContinuation types:")
    for ctype, count in h1['types'].most_common():
        report.append(f"  - {ctype}: {count}")
    
    if h1['truncated_chars']:
        avg_truncated = statistics.mean(h1['truncated_chars'])
        max_truncated = max(h1['truncated_chars'])
        report.append(f"\nTruncated characters:")
        report.append(f"  - Average: {avg_truncated:.0f}")
        report.append(f"  - Maximum: {max_truncated}")
    
    if h1['temperature_correlation']:
        avg_temp = statistics.mean(h1['temperature_correlation'])
        report.append(f"\nAverage temperature: {avg_temp:.3f}")
    
    report.append(f"\n{'CRITICAL' if h1['continuation_rate'] > 0.5 else 'WARNING'}: "
                 f"Continuation rate is {'VERY HIGH' if h1['continuation_rate'] > 0.8 else 'HIGH'}")
    report.append("")
    
    # H2: Dynamics Issues
    report.append("H2: DYNAMICS SYSTEM ANALYSIS")
    report.append("-" * 80)
    
    if h2['trust_on_praise']:
        report.append(f"Trust on praise events: {len(h2['trust_on_praise'])}")
        decreases = sum(1 for x in h2['trust_on_praise'] if x['delta'] < 0)
        if decreases > 0:
            report.append(f"  - CRITICAL: Trust DECREASED on praise in {decreases} cases!")
            avg_delta = statistics.mean(x['delta'] for x in h2['trust_on_praise'])
            report.append(f"  - Average delta: {avg_delta:.4f}")
    
    if h2['curiosity_stuck']:
        report.append(f"\nCuriosity stuck at 1.0: {len(h2['curiosity_stuck'])} times")
        report.append(f"  - CRITICAL: Curiosity has no decay mechanism!")
    
    if h2['arousal_vs_novelty']:
        report.append(f"\nArousal decreased despite high novelty: {len(h2['arousal_vs_novelty'])} times")
        for event in h2['arousal_vs_novelty'][:3]:  # Show first 3
            report.append(f"  - Novelty={event['novelty']:.3f}, "
                         f"Arousal: {event['arousal_before']:.3f} → {event['arousal_after']:.3f} "
                         f"(Δ{event['delta']:.3f})")
    
    if h2['issues_found']:
        report.append(f"\nIssues summary ({len(h2['issues_found'])} total):")
        for issue in h2['issues_found'][:5]:  # Show first 5
            report.append(f"  - {issue}")
    
    report.append("")
    
    # H3: Surprise Loss
    report.append("H3: SURPRISE SYSTEM ANALYSIS")
    report.append("-" * 80)
    report.append(f"Logprobs extracted: {h3['logprobs_extracted']}")
    report.append(f"Logprobs missing: {h3['logprobs_missing']}")
    report.append(f"Heuristic fallback: {h3['heuristic_fallback']}")
    
    if h3['computed']:
        report.append(f"\nSurprise computed: {len(h3['computed'])} times")
        avg_computed = statistics.mean(x['value'] for x in h3['computed'] if x['value'])
        report.append(f"  - Average value: {avg_computed:.3f}")
    
    if h3['used']:
        report.append(f"\nSurprise used in dynamics: {len(h3['used'])} times")
        avg_used = statistics.mean(x['value'] for x in h3['used'] if x['value'])
        report.append(f"  - Average value: {avg_used:.3f}")
    
    if h3['loss_events']:
        report.append(f"\nSurprise LOSS detected: {len(h3['loss_events'])} times")
        report.append(f"  - CRITICAL: Computed surprise is being lost!")
        avg_loss_pct = statistics.mean(x['loss_pct'] for x in h3['loss_events'])
        report.append(f"  - Average loss: {avg_loss_pct:.1f}%")
        
        # Show worst cases
        worst = sorted(h3['loss_events'], key=lambda x: x['loss_pct'], reverse=True)[:3]
        report.append(f"\n  Worst cases:")
        for event in worst:
            report.append(f"    - Step {event['step']}: "
                         f"computed={event['computed']:.3f}, "
                         f"used={event['used']:.3f}, "
                         f"loss={event['loss_pct']:.1f}%")
    
    report.append("")
    
    # Summary & Recommendations
    report.append("=" * 80)
    report.append("SUMMARY & RECOMMENDATIONS")
    report.append("=" * 80)
    
    critical_issues = []
    if h1['continuation_rate'] > 0.5:
        critical_issues.append("H1: Dialogue continuation rate > 50%")
    if any(x['delta'] < 0 for x in h2['trust_on_praise']):
        critical_issues.append("H2: Trust decreases on praise (inverted logic)")
    if len(h2['curiosity_stuck']) > 0:
        critical_issues.append("H2: Curiosity stuck at 1.0 (no decay)")
    if len(h2['arousal_vs_novelty']) > 0:
        critical_issues.append("H2: Arousal not responding to novelty")
    if len(h3['loss_events']) > 0:
        critical_issues.append("H3: Surprise computed but lost before use")
    
    report.append(f"\nCritical issues found: {len(critical_issues)}")
    for i, issue in enumerate(critical_issues, 1):
        report.append(f"  {i}. {issue}")
    
    report.append("\nRecommended fixes:")
    report.append("  1. H1: Add stop sequences to prevent dialogue continuation")
    report.append("  2. H1: Implement prompt engineering to reinforce single-turn responses")
    report.append("  3. H2: Fix trust logic - praise should INCREASE trust")
    report.append("  4. H2: Add curiosity decay mechanism (return to baseline 0.5)")
    report.append("  5. H2: Add novelty influence on arousal (high novelty → increase arousal)")
    report.append("  6. H3: Ensure logprobs are saved to correct attribute names")
    report.append("  7. H3: Add validation that surprise flows from backend to dynamics")
    
    report.append("")
    report.append("=" * 80)
    
    return "\n".join(report)

def main():
    log_path = Path("logs/latest.log")
    
    if not log_path.exists():
        print(f"Error: {log_path} not found")
        return
    
    print("Analyzing logs...")
    
    h1 = analyze_dialogue_continuations(log_path)
    h2 = analyze_dynamics_issues(log_path)
    h3 = analyze_surprise_loss(log_path)
    
    report = generate_report(h1, h2, h3)
    
    # Print to console
    print(report)
    
    # Save to file
    report_path = Path("logs/diagnostic_report.txt")
    report_path.write_text(report, encoding='utf-8')
    print(f"\nReport saved to: {report_path}")

if __name__ == "__main__":
    main()
