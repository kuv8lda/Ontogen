"""Pytest rerun guard: при падении теста 1 повтор, агрегация flaky_tests.json."""
import subprocess
import sys
import json
from pathlib import Path

def run_with_rerun():
    """Запускает pytest с автоматическим повтором упавших тестов."""
    root = Path(__file__).resolve().parents[1]
    flaky_file = root / 'logs' / 'flaky_tests.json'
    flaky_file.parent.mkdir(parents=True, exist_ok=True)
    
    # Загружаем существующие данные
    flaky_data = {}
    if flaky_file.exists():
        try:
            flaky_data = json.loads(flaky_file.read_text())
        except Exception:
            flaky_data = {}
    
    # Первый прогон
    result = subprocess.run(
        [sys.executable, '-m', 'pytest', '-v', '--tb=short'] + sys.argv[1:],
        capture_output=True,
        text=True,
        cwd=str(root)
    )
    
    if result.returncode == 0:
        print(result.stdout)
        return 0
    
    # Парсим упавшие тесты
    failed = []
    for line in result.stdout.split('\n'):
        if 'FAILED' in line:
            parts = line.split('::')
            if len(parts) >= 2:
                test_id = '::'.join(parts[:2])
                failed.append(test_id)
    
    if not failed:
        print(result.stdout)
        return result.returncode
    
    print(f"\n{len(failed)} tests failed, retrying once...\n")
    
    # Повторный прогон только упавших
    rerun_result = subprocess.run(
        [sys.executable, '-m', 'pytest', '-v', '--tb=short'] + failed,
        capture_output=True,
        text=True,
        cwd=str(root)
    )
    
    # Обновляем flaky_data
    for test_id in failed:
        if rerun_result.returncode == 0 or test_id not in rerun_result.stdout:
            # Тест прошёл при повторе = flaky
            if test_id not in flaky_data:
                flaky_data[test_id] = {'count': 0, 'seeds': []}
            flaky_data[test_id]['count'] += 1
    
    # Сохраняем
    flaky_file.write_text(json.dumps(flaky_data, indent=2))
    
    print(result.stdout)
    print(rerun_result.stdout)
    
    return rerun_result.returncode

if __name__ == '__main__':
    sys.exit(run_with_rerun())
