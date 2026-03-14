#!/usr/bin/env python3
"""Real-time dashboard for Ontogen agent visualization."""

import json
import time
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from collections import deque
import numpy as np

class OntogenDashboard:
    def __init__(self, log_file="logs/latest.log", max_points=100):
        self.log_file = Path(log_file)
        self.max_points = max_points
        
        # Data buffers
        self.timestamps = deque(maxlen=max_points)
        self.trust = deque(maxlen=max_points)
        self.valence = deque(maxlen=max_points)
        self.arousal = deque(maxlen=max_points)
        self.curiosity = deque(maxlen=max_points)
        self.novelty = deque(maxlen=max_points)
        self.surprise = deque(maxlen=max_points)
        
        self.last_position = 0
        
        # Setup plot
        self.fig, self.axes = plt.subplots(2, 2, figsize=(12, 8))
        self.fig.suptitle('Ontogen Agent Real-time State', fontsize=16)
        
        # Initialize empty plots
        self.lines = {}
        self._setup_plots()
        
    def _setup_plots(self):
        # Emotional state (top-left)
        ax1 = self.axes[0, 0]
        ax1.set_title('Emotional State')
        ax1.set_ylim(0, 1)
        self.lines['trust'] = ax1.plot([], [], 'b-', label='Trust')[0]
        self.lines['valence'] = ax1.plot([], [], 'g-', label='Valence')[0]
        self.lines['arousal'] = ax1.plot([], [], 'r-', label='Arousal')[0]
        ax1.legend()
        ax1.grid(True)
        
        # Cognitive state (top-right)
        ax2 = self.axes[0, 1]
        ax2.set_title('Cognitive State')
        ax2.set_ylim(0, 1)
        self.lines['curiosity'] = ax2.plot([], [], 'purple', label='Curiosity')[0]
        self.lines['novelty'] = ax2.plot([], [], 'orange', label='Novelty')[0]
        ax2.legend()
        ax2.grid(True)
        
        # Surprise (bottom-left)
        ax3 = self.axes[1, 0]
        ax3.set_title('Surprise')
        ax3.set_ylim(0, 1)
        self.lines['surprise'] = ax3.plot([], [], 'red', label='Surprise')[0]
        ax3.legend()
        ax3.grid(True)
        
        # State space (bottom-right)
        ax4 = self.axes[1, 1]
        ax4.set_title('Valence-Arousal Space')
        ax4.set_xlim(0, 1)
        ax4.set_ylim(0, 1)
        ax4.set_xlabel('Valence')
        ax4.set_ylabel('Arousal')
        self.scatter = ax4.scatter([], [], c='blue', s=50, alpha=0.6)
        ax4.grid(True)
        
    def parse_log_line(self, line):
        """Parse JSON log line for state metrics."""
        try:
            if '"event": "metrics.summary.state"' in line:
                data = json.loads(line)
                return {
                    'timestamp': time.time(),
                    'trust': data.get('trust', 0),
                    'valence': data.get('valence', 0),
                    'arousal': 0.15,  # Default from logs
                    'curiosity': data.get('curiosity', 0),
                    'novelty': data.get('novelty', 0),
                    'surprise': data.get('surprise', 0)
                }
        except (json.JSONDecodeError, KeyError):
            pass
        return None
        
    def update_data(self):
        """Read new data from log file."""
        if not self.log_file.exists():
            return
            
        try:
            with open(self.log_file, 'r', encoding='utf-8') as f:
                f.seek(self.last_position)
                new_lines = f.readlines()
                self.last_position = f.tell()
                
            for line in new_lines:
                state = self.parse_log_line(line)
                if state:
                    self.timestamps.append(state['timestamp'])
                    self.trust.append(state['trust'])
                    self.valence.append(state['valence'])
                    self.arousal.append(state['arousal'])
                    self.curiosity.append(state['curiosity'])
                    self.novelty.append(state['novelty'])
                    self.surprise.append(state['surprise'])
                    
        except Exception as e:
            print(f"Error reading log: {e}")
            
    def animate(self, frame):
        """Animation update function."""
        self.update_data()
        
        if not self.timestamps:
            return list(self.lines.values()) + [self.scatter]
            
        # Convert to arrays
        x = list(range(len(self.timestamps)))
        
        # Update line plots
        self.lines['trust'].set_data(x, list(self.trust))
        self.lines['valence'].set_data(x, list(self.valence))
        self.lines['arousal'].set_data(x, list(self.arousal))
        self.lines['curiosity'].set_data(x, list(self.curiosity))
        self.lines['novelty'].set_data(x, list(self.novelty))
        self.lines['surprise'].set_data(x, list(self.surprise))
        
        # Update x-axis limits
        for ax in self.axes.flat:
            if ax != self.axes[1, 1]:  # Skip scatter plot
                ax.set_xlim(max(0, len(x) - self.max_points), len(x))
                
        # Update scatter plot (valence-arousal space)
        if len(self.valence) > 0:
            self.scatter.set_offsets(np.column_stack([list(self.valence), list(self.arousal)]))
            
        return list(self.lines.values()) + [self.scatter]
        
    def run(self):
        """Start the real-time dashboard."""
        ani = animation.FuncAnimation(
            self.fig, self.animate, interval=1000, blit=False, cache_frame_data=False
        )
        plt.tight_layout()
        plt.show()

if __name__ == "__main__":
    dashboard = OntogenDashboard()
    print("Starting Ontogen real-time dashboard...")
    print("Make sure the agent is running to see live data.")
    dashboard.run()