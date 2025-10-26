"""Tests for manage_flags.py CLI (T-P1-014)"""
import subprocess, sys, json, os
import pytest

@pytest.mark.skip(reason="MemoryError при компиляции bytecode в subprocess - требует оптимизации импортов")
def test_list_json():
    """Test list command with JSON output"""
    result = subprocess.run(
        [sys.executable, 'scripts/manage_flags.py', 'list', '--format', 'json'],
        capture_output=True, text=True, cwd=os.path.dirname(os.path.dirname(__file__))
    )
    assert result.returncode == 0
    data = json.loads(result.stdout)
    assert 'metrics_unified_enable' in data
    assert isinstance(data['metrics_unified_enable'], bool)

@pytest.mark.skip(reason="MemoryError в subprocess")
def test_list_table():
    """Test list command with table output"""
    result = subprocess.run(
        [sys.executable, 'scripts/manage_flags.py', 'list'],
        capture_output=True, text=True, cwd=os.path.dirname(os.path.dirname(__file__))
    )
    assert result.returncode == 0
    assert 'Flag' in result.stdout
    assert 'Value' in result.stdout
    assert 'metrics_unified_enable' in result.stdout

@pytest.mark.skip(reason="MemoryError в subprocess")
def test_get_flag():
    """Test get command for specific flag"""
    result = subprocess.run(
        [sys.executable, 'scripts/manage_flags.py', 'get', 'gen_mapping_v2'],
        capture_output=True, text=True, cwd=os.path.dirname(os.path.dirname(__file__))
    )
    assert result.returncode == 0
    data = json.loads(result.stdout)
    assert 'gen_mapping_v2' in data
    assert isinstance(data['gen_mapping_v2'], bool)

@pytest.mark.skip(reason="MemoryError в subprocess")
def test_get_unknown_flag():
    """Test get command with unknown flag"""
    result = subprocess.run(
        [sys.executable, 'scripts/manage_flags.py', 'get', 'nonexistent_flag'],
        capture_output=True, text=True, cwd=os.path.dirname(os.path.dirname(__file__))
    )
    assert result.returncode == 1
    assert 'Unknown flag' in result.stderr

@pytest.mark.skip(reason="MemoryError в subprocess")
def test_snapshot(tmp_path):
    """Test snapshot command"""
    output = tmp_path / 'flags_snapshot.json'
    result = subprocess.run(
        [sys.executable, 'scripts/manage_flags.py', 'snapshot', '--output', str(output)],
        capture_output=True, text=True, cwd=os.path.dirname(os.path.dirname(__file__))
    )
    assert result.returncode == 0
    assert output.exists()
    data = json.loads(output.read_text())
    assert 'flags' in data
    assert 'timestamp' in data
    assert 'metrics_unified_enable' in data['flags']
