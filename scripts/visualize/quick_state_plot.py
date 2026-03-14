#!/usr/bin/env python3
"""Quick visualization of current agent state from logs."""

import json
import matplotlib.pyplot as plt
from pathlib import Path
import re

def extract_state_from_logs(log_file="logs/latest.log"):
    """Extract state metrics from log file."""
    states = []
    
    if not Path(log_file).exists():
        print(f"Log file {log_file} not found")
        return states
        
    with open(log_file, 'r', encoding='utf-8') as f:
        for line in f:
            try:
                if '"event": "metrics.summary.state"' in line:
                    data = json.loads(line)
                    states.append({
                        'trust': data.get('trust', 0),
                        'valence': data.get('valence', 0),
                        'curiosity': data.get('curiosity', 0),
                        'novelty': data.get('novelty', 0),
                        'surprise': data.get('surprise', 0),
                        'sentiment': data.get('sentiment', 0)
                    })
            except (json.JSONDecodeError, KeyError):
                continue
                
    return states

def plot_current_state():
    """Create visualization of current agent state."""
    states = extract_state_from_logs()
    
    if not states:
        print("No state data found in logs")
        return
        
    print(f"Found {len(states)} state records")
    
    # Get latest state
    latest = states[-1]
    
    # Create visualization
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(12, 8))
    fig.suptitle(f'Ontogen Current State (Latest of {len(states)} records)', fontsize=16)
    
    # Bar chart of current values
    metrics = list(latest.keys())
    values = list(latest.values())
    
    ax1.bar(metrics, values, color=['blue', 'green', 'purple', 'orange', 'red', 'gray'])
    ax1.set_title('Current State Values')
    ax1.set_ylim(0, 1)
    ax1.tick_params(axis='x', rotation=45)
    
    # Time series if we have multiple states
    if len(states) > 1:
        steps = list(range(len(states)))
        
        ax2.plot(steps, [s['trust'] for s in states], 'b-', label='Trust')
        ax2.plot(steps, [s['valence'] for s in states], 'g-', label='Valence')
        ax2.set_title('Emotional Evolution')
        ax2.legend()
        ax2.grid(True)
        
        ax3.plot(steps, [s['curiosity'] for s in states], 'purple', label='Curiosity')
        ax3.plot(steps, [s['novelty'] for s in states], 'orange', label='Novelty')
        ax3.set_title('Cognitive Evolution')
        ax3.legend()
        ax3.grid(True)
        
        # Valence-Arousal space (using surprise as proxy for arousal)
        valences = [float(s['valence']) if s['valence'] else 0.0 for s in states]
        surprises = [float(s['surprise']) if s['surprise'] else 0.0 for s in states]
        
        ax4.scatter(valences, surprises, alpha=0.7, c='blue')
        ax4.set_xlabel('Valence')
        ax4.set_ylabel('Surprise')
        ax4.set_title('Emotional Space Trajectory')
        ax4.grid(True)
    else:
        ax2.text(0.5, 0.5, 'Need more data\nfor time series', 
                ha='center', va='center', transform=ax2.transAxes)
        ax3.text(0.5, 0.5, 'Need more data\nfor evolution', 
                ha='center', va='center', transform=ax3.transAxes)
        ax4.text(0.5, 0.5, 'Need more data\nfor trajectory', 
                ha='center', va='center', transform=ax4.transAxes)
    
    plt.tight_layout()
    plt.show()
    
    # Print summary
    print("\nCurrent State Summary:")
    for metric, value in latest.items():
        print(f"  {metric}: {value:.3f}")

if __name__ == "__main__":
    plot_current_state()