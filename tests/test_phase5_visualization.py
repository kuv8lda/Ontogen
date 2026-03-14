"""Tests for Phase 5.5 Enhanced Visualization (T-P4-049 Phase 5.5)"""
import pytest
import json
import tempfile
import os


def test_calculate_point_size_basic():
    """Проверяет базовое вычисление размера точки."""
    from scripts.visualize.trajectory_map import calculate_point_size
    
    event = {
        'visit_count': 0,
        'attachments': [],
        'emotional_trace': []
    }
    
    size = calculate_point_size(event)
    assert size == 100  # Base size


def test_calculate_point_size_with_visits():
    """Проверяет размер с учётом посещений."""
    from scripts.visualize.trajectory_map import calculate_point_size
    
    event = {
        'visit_count': 10,
        'attachments': [],
        'emotional_trace': []
    }
    
    size = calculate_point_size(event)
    assert size > 100
    assert size <= 500


def test_calculate_point_size_with_attachments():
    """Проверяет размер с учётом attachments."""
    from scripts.visualize.trajectory_map import calculate_point_size
    
    event = {
        'visit_count': 0,
        'attachments': [{'type': 'insight'}, {'type': 'creation'}],
        'emotional_trace': []
    }
    
    size = calculate_point_size(event)
    assert size > 100


def test_calculate_point_size_with_emotional_trace():
    """Проверяет размер с учётом emotional_trace."""
    from scripts.visualize.trajectory_map import calculate_point_size
    
    event = {
        'visit_count': 0,
        'attachments': [],
        'emotional_trace': [(1.0, 0.8), (2.0, 0.9), (3.0, 0.7)]
    }
    
    size = calculate_point_size(event)
    assert size > 100


def test_calculate_point_size_combined():
    """Проверяет комбинированный размер."""
    from scripts.visualize.trajectory_map import calculate_point_size
    
    event = {
        'visit_count': 5,
        'attachments': [{'type': 'insight'}],
        'emotional_trace': [(1.0, 0.7)]
    }
    
    size = calculate_point_size(event)
    assert 100 < size <= 500


def test_plot_with_branches():
    """Проверяет отрисовку с ветками."""
    from scripts.visualize.trajectory_map import plot_trajectory_2d
    
    events = [
        {'x': 0.0, 'y': 0.0, 'topic_preview': 'A', 'point_id': 'p1', 'branch_links': {}},
        {'x': 1.0, 'y': 1.0, 'topic_preview': 'B', 'point_id': 'p2', 'branch_links': {'alt1': 'p3'}},
        {'x': 1.5, 'y': 0.5, 'topic_preview': 'B_alt', 'point_id': 'p3', 'branch_links': {}}
    ]
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output = os.path.join(tmpdir, 'test_branches.png')
        plot_trajectory_2d(events, output, show_branches=True)
        assert os.path.exists(output)


def test_annotate_branches():
    """Проверяет аннотации веток."""
    from scripts.visualize.trajectory_map import annotate_branches
    import matplotlib.pyplot as plt
    
    events = [
        {'x': 0.0, 'y': 0.0, 'point_id': 'p1', 'branch_links': {'alt1': 'p2'}},
        {'x': 1.0, 'y': 1.0, 'point_id': 'p2', 'branch_links': {}}
    ]
    
    fig, ax = plt.subplots()
    annotate_branches(events, ax)
    
    # Должна быть хотя бы одна линия
    assert len(ax.lines) > 0
    plt.close(fig)


def test_color_by_valence():
    """Проверяет цветовую кодировку по valence."""
    from scripts.visualize.trajectory_map import plot_trajectory_2d
    
    events = [
        {'x': 0.0, 'y': 0.0, 'topic_preview': 'A', 'metadata': {'sentiment': 0.8}},
        {'x': 1.0, 'y': 1.0, 'topic_preview': 'B', 'metadata': {'sentiment': -0.5}}
    ]
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output = os.path.join(tmpdir, 'test_valence.png')
        plot_trajectory_2d(events, output, color_by='valence')
        assert os.path.exists(output)


def test_annotation_with_alternatives():
    """Проверяет аннотации с количеством альтернатив."""
    from scripts.visualize.trajectory_map import plot_trajectory_2d
    
    events = [
        {'x': 0.0, 'y': 0.0, 'topic_preview': 'Main', 'branch_links': {'alt1': 'p2', 'alt2': 'p3'}}
    ]
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output = os.path.join(tmpdir, 'test_annot.png')
        plot_trajectory_2d(events, output, annotate=True)
        assert os.path.exists(output)


def test_draw_window():
    """Проверяет отрисовку окна с fade zone."""
    from scripts.visualize.trajectory_map import draw_window
    import matplotlib.pyplot as plt
    
    fig, ax = plt.subplots()
    draw_window(ax, 0.0, 0.0, 5.0)
    
    # Должно быть 2 круга (core + fade)
    assert len(ax.patches) == 2
    plt.close(fig)
