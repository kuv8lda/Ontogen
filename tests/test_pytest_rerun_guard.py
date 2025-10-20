"""Tests for pytest_rerun_guard."""
import json
import subprocess
import sys
from pathlib import Path


def test_rerun_guard_creates_flaky_json(tmp_path, monkeypatch):
    """Rerun guard создаёт flaky_tests.json при обнаружении flaky теста."""
    root = Path(__file__).resolve().parents[1]
    script = root / 'scripts' / 'pytest_rerun_guard.py'
    
    # Создаём временный тестовый файл с flaky тестом
    test_file = tmp_path / 'test_flaky.py'
    test_file.write_text("""
import random
def test_flaky():
    assert random.random() > 0.3
""")
    
    # Запускаем rerun guard
    result = subprocess.run(
        [sys.executable, str(script), str(test_file)],
        capture_output=True,
        text=True,
        cwd=str(root)
    )
    
    # Проверяем что создан flaky_tests.json
    flaky_file = root / 'logs' / 'flaky_tests.json'
    assert flaky_file.exists()


def test_rerun_guard_aggregates_counts(tmp_path):
    """Rerun guard агрегирует счётчики flaky тестов."""
    root = Path(__file__).resolve().parents[1]
    flaky_file = root / 'logs' / 'flaky_tests.json'
    
    # Инициализируем с существующими данными
    flaky_file.parent.mkdir(parents=True, exist_ok=True)
    flaky_file.write_text(json.dumps({'test_example::test_old': {'count': 2, 'seeds': []}}))
    
    # Создаём тестовый файл
    test_file = tmp_path / 'test_new_flaky.py'
    test_file.write_text("""
import random
def test_new():
    assert random.random() > 0.4
""")
    
    script = root / 'scripts' / 'pytest_rerun_guard.py'
    subprocess.run(
        [sys.executable, str(script), str(test_file)],
        capture_output=True,
        cwd=str(root)
    )
    
    # Проверяем что старые данные сохранены
    data = json.loads(flaky_file.read_text())
    assert 'test_example::test_old' in data
    assert data['test_example::test_old']['count'] == 2
