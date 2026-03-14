"""
Tests for Trajectory Visualization (T-P3-041)
"""
import json
import os
import tempfile
import pytest
from pathlib import Path


@pytest.fixture
def sample_trajectory_log():
    """Создаёт временный лог с траекторией."""
    events = [
        {
            "event": "internal_world.point_added",
            "x": 0.5, "y": 1.2,
            "topic_preview": "First observation",
            "accessibility": 1.0,
            "point_id": "p1"
        },
        {
            "event": "internal_world.point_added",
            "x": 1.3, "y": 0.8,
            "topic_preview": "Second observation",
            "accessibility": 0.95,
            "point_id": "p2"
        },
        {
            "event": "internal_world.point_added",
            "x": 2.1, "y": 1.5,
            "topic_preview": "Third observation",
            "accessibility": 0.85,
            "point_id": "p3"
        }
    ]
    
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.jsonl') as f:
        for e in events:
            f.write(json.dumps(e) + '\n')
        log_path = f.name
    
    yield log_path
    os.unlink(log_path)


def test_load_trajectory_events(sample_trajectory_log):
    """Проверяет загрузку событий из лога."""
    from scripts.visualize.trajectory_map import load_trajectory_events
    
    events = load_trajectory_events(sample_trajectory_log)
    assert len(events) == 3
    assert events[0]['x'] == 0.5
    assert events[0]['topic_preview'] == "First observation"


def test_plot_trajectory_2d_generation(sample_trajectory_log):
    """Проверяет генерацию 2D графика."""
    from scripts.visualize.trajectory_map import load_trajectory_events, plot_trajectory_2d
    
    events = load_trajectory_events(sample_trajectory_log)
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output = os.path.join(tmpdir, 'test_2d.png')
        plot_trajectory_2d(events, output, color_by='time', annotate=True)
        
        assert os.path.exists(output)
        assert os.path.getsize(output) > 1000  # Не пустой файл


def test_plot_trajectory_3d_generation(sample_trajectory_log):
    """Проверяет генерацию 3D графика."""
    from scripts.visualize.trajectory_map import load_trajectory_events, plot_trajectory_3d
    
    events = load_trajectory_events(sample_trajectory_log)
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output = os.path.join(tmpdir, 'test_3d.png')
        plot_trajectory_3d(events, output, color_by='time')
        
        assert os.path.exists(output)
        assert os.path.getsize(output) > 1000


def test_color_mapping_time(sample_trajectory_log):
    """Проверяет цветовую кодировку по времени."""
    from scripts.visualize.trajectory_map import load_trajectory_events, plot_trajectory_2d
    
    events = load_trajectory_events(sample_trajectory_log)
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output = os.path.join(tmpdir, 'test_color_time.png')
        plot_trajectory_2d(events, output, color_by='time', annotate=False)
        
        assert os.path.exists(output)


def test_color_mapping_accessibility(sample_trajectory_log):
    """Проверяет цветовую кодировку по accessibility."""
    from scripts.visualize.trajectory_map import load_trajectory_events, plot_trajectory_2d
    
    events = load_trajectory_events(sample_trajectory_log)
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output = os.path.join(tmpdir, 'test_color_acc.png')
        plot_trajectory_2d(events, output, color_by='accessibility', annotate=False)
        
        assert os.path.exists(output)


def test_annotation_placement(sample_trajectory_log):
    """Проверяет размещение аннотаций."""
    from scripts.visualize.trajectory_map import load_trajectory_events, annotate_topics
    import matplotlib.pyplot as plt
    
    events = load_trajectory_events(sample_trajectory_log)
    
    fig, ax = plt.subplots()
    x = [e['x'] for e in events]
    y = [e['y'] for e in events]
    ax.scatter(x, y)
    
    # Не должно падать
    annotate_topics(events, ax, max_annotations=2)
    
    plt.close(fig)


def test_empty_log_handling():
    """Проверяет обработку пустого лога."""
    from scripts.visualize.trajectory_map import load_trajectory_events, plot_trajectory_2d
    
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.jsonl') as f:
        log_path = f.name
    
    try:
        events = load_trajectory_events(log_path)
        assert len(events) == 0
        
        # Не должно падать на пустом списке
        with tempfile.TemporaryDirectory() as tmpdir:
            output = os.path.join(tmpdir, 'empty.png')
            plot_trajectory_2d(events, output)
            # Файл не создаётся для пустого списка
            assert not os.path.exists(output)
    finally:
        os.unlink(log_path)


def test_interactive_plot_generation(sample_trajectory_log):
    """Проверяет генерацию интерактивного графика (если plotly доступен)."""
    pytest.importorskip('plotly')
    
    from scripts.visualize.trajectory_map import load_trajectory_events, plot_trajectory_interactive
    
    events = load_trajectory_events(sample_trajectory_log)
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output = os.path.join(tmpdir, 'test_interactive.html')
        plot_trajectory_interactive(events, output)
        
        assert os.path.exists(output)
        assert os.path.getsize(output) > 1000
        
        # Проверяем что HTML содержит plotly
        with open(output, 'r', encoding='utf-8') as f:
            content = f.read()
            assert 'plotly' in content.lower()
