"""
Trajectory Map Visualization (T-P3-041, T-P4-049 Phase 4)

Визуализирует траекторию агента в семантическом пространстве Internal World.
Читает logs/internal_world.jsonl и создаёт 2D/3D графики с цветовой кодировкой.
"""
import json
import os
from pathlib import Path
from typing import List, Dict, Optional
import argparse


def load_trajectory_events(log_path: str = "logs/internal_world.jsonl") -> List[Dict]:
    """Загружает события internal_world.point_added из лога."""
    events = []
    if not os.path.exists(log_path):
        return events
    
    with open(log_path, 'r', encoding='utf-8') as f:
        for line in f:
            try:
                event = json.loads(line.strip())
                if event.get('event') == 'internal_world.point_added':
                    events.append(event)
            except json.JSONDecodeError:
                continue
    return events


def calculate_point_size(event: Dict) -> float:
    """Вычисляет размер точки через calculate_size() формулу."""
    visit_count = event.get('visit_count', 0)
    attachments = len(event.get('attachments', []))
    emotional_trace = event.get('emotional_trace', [])
    
    visit_component = min(visit_count / 10.0, 1.0)
    attachment_component = min(attachments / 5.0, 1.0)
    
    if emotional_trace:
        recent_arousal = [a for _, a in emotional_trace[-10:]]
        emotional_component = sum(recent_arousal) / len(recent_arousal) if recent_arousal else 0.0
    else:
        emotional_component = 0.0
    
    size_factor = visit_component * 0.4 + attachment_component * 0.3 + emotional_component * 0.3
    return 100 + size_factor * 400  # 100-500 range


def plot_trajectory_2d(events: List[Dict], output_path: str = "trajectory_map.png",
                       color_by: str = "time", annotate: bool = True, show_branches: bool = False):
    """Создаёт 2D scatter plot траектории."""
    import matplotlib.pyplot as plt
    import numpy as np
    
    if not events:
        print("No trajectory events found")
        return
    
    x = [e['x'] for e in events]
    y = [e['y'] for e in events]
    
    # Размер через calculate_size()
    sizes = [calculate_point_size(e) for e in events]
    
    # Цветовая кодировка
    if color_by == "time":
        colors = np.arange(len(events))
        cmap = 'viridis'
        label = 'Time (step)'
    elif color_by == "accessibility":
        colors = [e.get('accessibility', 1.0) for e in events]
        cmap = 'RdYlGn'
        label = 'Accessibility'
    elif color_by == "valence":
        # HSV color mapping: valence -> hue
        colors = []
        for e in events:
            valence = e.get('metadata', {}).get('sentiment', 0.0)
            # Map sentiment [-1, 1] to valence [0, 1]
            valence_norm = (valence + 1.0) / 2.0
            colors.append(valence_norm)
        cmap = 'RdYlBu_r'  # Red (high) -> Yellow -> Blue (low)
        label = 'Valence'
    else:
        colors = 'blue'
        cmap = None
        label = None
    
    fig, ax = plt.subplots(figsize=(12, 8))
    scatter = ax.scatter(x, y, c=colors, cmap=cmap, s=sizes, alpha=0.6, edgecolors='black')
    
    # Линия траектории
    ax.plot(x, y, 'k-', alpha=0.3, linewidth=1)
    
    # Ветки (если запрошено)
    if show_branches:
        annotate_branches(events, ax)
    
    # Аннотации
    if annotate:
        for i, e in enumerate(events):
            if i % max(1, len(events) // 10) == 0:  # Каждая 10-я точка
                topic = e.get('topic_preview', '')[:20]
                alternatives = len(e.get('branch_links', {}))
                label = f"{topic}" + (f" [{alternatives}]" if alternatives > 0 else "")
                ax.annotate(label, (x[i], y[i]), fontsize=8, alpha=0.7,
                           xytext=(5, 5), textcoords='offset points')
    
    # Маркер старта и финиша
    ax.scatter(x[0], y[0], c='green', s=300, marker='*', label='Start', zorder=5)
    ax.scatter(x[-1], y[-1], c='red', s=300, marker='X', label='Current', zorder=5)
    
    if cmap:
        cbar = plt.colorbar(scatter, ax=ax)
        cbar.set_label(label)
    
    ax.set_xlabel('X (PCA Component 1)')
    ax.set_ylabel('Y (PCA Component 2)')
    ax.set_title(f'Internal World Trajectory ({len(events)} points)')
    ax.legend()
    ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=150)
    print(f"Saved 2D trajectory to {output_path}")


def plot_trajectory_3d(events: List[Dict], output_path: str = "trajectory_map_3d.png",
                       color_by: str = "time", show_terrain: bool = False, terrain_method: str = "linear"):
    """Создаёт 3D scatter plot траектории (z = accessibility)."""
    import matplotlib.pyplot as plt
    import numpy as np
    from mpl_toolkits.mplot3d import Axes3D
    
    if not events:
        print("No trajectory events found")
        return
    
    x = [e['x'] for e in events]
    y = [e['y'] for e in events]
    z = [e.get('z', e.get('accessibility', 1.0)) for e in events]
    
    if color_by == "time":
        colors = np.arange(len(events))
        cmap = 'viridis'
    else:
        colors = z
        cmap = 'RdYlGn'
    
    fig = plt.figure(figsize=(14, 10))
    ax = fig.add_subplot(111, projection='3d')
    
    scatter = ax.scatter(x, y, z, c=colors, cmap=cmap, s=100, alpha=0.6, edgecolors='black')
    ax.plot(x, y, z, 'k-', alpha=0.3, linewidth=1)
    
    ax.scatter(x[0], y[0], z[0], c='green', s=300, marker='*', label='Start', zorder=5)
    ax.scatter(x[-1], y[-1], z[-1], c='red', s=300, marker='X', label='Current', zorder=5)
    
    # Terrain surface (if requested)
    if show_terrain:
        try:
            from src.core.terrain_interpolation import create_terrain_grid
            points = [(x[i], y[i], z[i]) for i in range(len(x))]
            grid_x, grid_y, grid_z = create_terrain_grid(points, resolution=30, method=terrain_method)
            if grid_x.size > 0:
                ax.plot_surface(grid_x, grid_y, grid_z, alpha=0.3, cmap='terrain', antialiased=True)
        except Exception as e:
            print(f"Failed to render terrain: {e}")
    
    ax.set_xlabel('X (PCA Component 1)')
    ax.set_ylabel('Y (PCA Component 2)')
    ax.set_zlabel('Z (Height)')
    ax.set_title(f'Internal World 3D Trajectory ({len(events)} points)')
    ax.legend()
    
    plt.colorbar(scatter, ax=ax, label='Time (step)' if color_by == "time" else 'Accessibility')
    plt.tight_layout()
    plt.savefig(output_path, dpi=150)
    print(f"Saved 3D trajectory to {output_path}")


def plot_trajectory_interactive(events: List[Dict], output_path: str = "trajectory_map_interactive.html"):
    """Создаёт интерактивный plotly график с hover tooltips."""
    try:
        import plotly.graph_objects as go
    except ImportError:
        print("plotly not installed, skipping interactive plot")
        return
    
    if not events:
        print("No trajectory events found")
        return
    
    x = [e['x'] for e in events]
    y = [e['y'] for e in events]
    z = [e.get('z', e.get('accessibility', 1.0)) for e in events]  # Use z if available
    topics = [e.get('topic_preview', '')[:50] for e in events]
    visit_counts = [e.get('visit_count', 0) for e in events]
    alternatives = [len(e.get('branch_links', {})) for e in events]
    
    # 3D scatter with enhanced hover info
    hover_text = []
    for i, e in enumerate(events):
        hover = f"<b>{topics[i]}</b><br>"
        hover += f"X: {x[i]:.2f}<br>Y: {y[i]:.2f}<br>Z: {z[i]:.2f}<br>"
        hover += f"Visits: {visit_counts[i]}<br>"
        hover += f"Alternatives: {alternatives[i]}"
        hover_text.append(hover)
    
    scatter = go.Scatter3d(
        x=x, y=y, z=z,
        mode='markers+lines',
        marker=dict(
            size=8,
            color=list(range(len(events))),
            colorscale='Viridis',
            showscale=True,
            colorbar=dict(title="Step"),
            line=dict(color='black', width=1)
        ),
        line=dict(color='gray', width=2),
        text=hover_text,
        hovertemplate='%{text}<extra></extra>',
        name='Trajectory'
    )
    
    # Маркеры старта/финиша
    start = go.Scatter3d(
        x=[x[0]], y=[y[0]], z=[z[0]],
        mode='markers',
        marker=dict(size=15, color='green', symbol='diamond'),
        name='Start'
    )
    
    current = go.Scatter3d(
        x=[x[-1]], y=[y[-1]], z=[z[-1]],
        mode='markers',
        marker=dict(size=15, color='red', symbol='x'),
        name='Current'
    )
    
    fig = go.Figure(data=[scatter, start, current])
    fig.update_layout(
        title=f'Internal World Interactive Trajectory ({len(events)} points)',
        scene=dict(
            xaxis_title='X (PCA Component 1)',
            yaxis_title='Y (PCA Component 2)',
            zaxis_title='Accessibility'
        ),
        width=1200,
        height=800
    )
    
    fig.write_html(output_path)
    print(f"Saved interactive trajectory to {output_path}")


def annotate_topics(events: List[Dict], ax, max_annotations: int = 10):
    """Добавляет текстовые аннотации тем на график."""
    if not events:
        return
    
    step = max(1, len(events) // max_annotations)
    for i in range(0, len(events), step):
        e = events[i]
        topic = e.get('topic_preview', '')[:20]
        ax.annotate(topic, (e['x'], e['y']), fontsize=8, alpha=0.7,
                   xytext=(5, 5), textcoords='offset points')


def annotate_branches(events: List[Dict], ax):
    """Показывает связи между ветками (если есть branch_links)."""
    point_map = {e.get('point_id'): e for e in events if 'point_id' in e}
    
    for e in events:
        branch_links = e.get('branch_links', {})
        if branch_links:
            for alt_id in branch_links.values():
                alt_e = point_map.get(alt_id)
                if alt_e:
                    ax.plot([e['x'], alt_e['x']], [e['y'], alt_e['y']],
                           'r--', alpha=0.5, linewidth=2, label='Branch' if 'Branch' not in [t.get_label() for t in ax.lines] else '')


def draw_window(ax, center_x: float, center_y: float, radius: float, fade_multiplier: float = 1.5):
    """Рисует окно с fade zone."""
    import matplotlib.patches as patches
    
    # Core zone
    core_circle = patches.Circle((center_x, center_y), radius, 
                                 fill=False, edgecolor='green', linewidth=2, 
                                 linestyle='--', label='Core zone')
    ax.add_patch(core_circle)
    
    # Fade zone
    fade_circle = patches.Circle((center_x, center_y), radius * fade_multiplier,
                                 fill=False, edgecolor='orange', linewidth=2,
                                 linestyle=':', label='Fade zone')
    ax.add_patch(fade_circle)


def main():
    parser = argparse.ArgumentParser(description="Visualize Internal World trajectory")
    parser.add_argument('--log', default='logs/internal_world.jsonl', help='Path to internal_world.jsonl')
    parser.add_argument('--output', default='trajectory_map.png', help='Output image path')
    parser.add_argument('--mode', choices=['2d', '3d', 'interactive', 'all'], default='all',
                       help='Visualization mode')
    parser.add_argument('--color-by', choices=['time', 'accessibility', 'valence'], default='time',
                       help='Color coding scheme')
    parser.add_argument('--no-annotate', action='store_true', help='Disable topic annotations')
    parser.add_argument('--show-branches', action='store_true', help='Show alternative branches')
    parser.add_argument('--show-window', action='store_true', help='Show semantic window')
    parser.add_argument('--window-radius', type=float, default=5.0, help='Window radius')
    parser.add_argument('--show-terrain', action='store_true', help='Show interpolated terrain surface (3D only)')
    parser.add_argument('--terrain-method', choices=['linear', 'cubic', 'rbf'], default='linear',
                       help='Terrain interpolation method')
    
    args = parser.parse_args()
    
    events = load_trajectory_events(args.log)
    if not events:
        print(f"No trajectory events found in {args.log}")
        return
    
    print(f"Loaded {len(events)} trajectory points")
    
    if args.mode in ['2d', 'all']:
        plot_trajectory_2d(events, args.output, color_by=args.color_by, 
                          annotate=not args.no_annotate, show_branches=args.show_branches)
        
        # Add window visualization if requested
        if args.show_window and events:
            import matplotlib.pyplot as plt
            fig = plt.gcf()
            ax = fig.gca()
            last_event = events[-1]
            draw_window(ax, last_event['x'], last_event['y'], args.window_radius)
            plt.savefig(args.output, dpi=150)
            print(f"Added semantic window to {args.output}")
    
    if args.mode in ['3d', 'all']:
        output_3d = args.output.replace('.png', '_3d.png')
        plot_trajectory_3d(events, output_3d, color_by=args.color_by, 
                          show_terrain=args.show_terrain, terrain_method=args.terrain_method)
    
    if args.mode in ['interactive', 'all']:
        output_html = args.output.replace('.png', '_interactive.html')
        plot_trajectory_interactive(events, output_html)


if __name__ == '__main__':
    main()
