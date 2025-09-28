import os
import importlib
import shutil
from pathlib import Path


def test_atomic_backup_creation(monkeypatch, tmp_path):
    """Проверяет что при MEMORY_BACKUP_ATOMIC=True создаётся каталог backup без sentinel.

    Сценарий:
      1. Создаём временную директорию memory_db с псевдоданными.
      2. Патчим MEMORY_DB_PATH и конфиг флаги.
      3. Форсим _attempt_backup_on_failure() (без cooldown) и проверяем структуру.
    """
    import config as cfg
    monkeypatch.setattr(cfg, 'MEMORY_BACKUP_ENABLED', True, raising=False)
    monkeypatch.setattr(cfg, 'MEMORY_BACKUP_COOLDOWN_SEC', 0.0, raising=False)
    monkeypatch.setattr(cfg, 'MEMORY_BACKUP_ATOMIC', True, raising=False)
    monkeypatch.setattr(cfg, 'MEMORY_BACKUP_RETENTION', 3, raising=False)

    # Создаем pseudo memory_db
    memory_db_dir = tmp_path / 'memory_db'
    memory_db_dir.mkdir()
    (memory_db_dir / 'collection1').mkdir()
    (memory_db_dir / 'collection1' / 'data.bin').write_text('testdata', encoding='utf-8')

    mem_mod = importlib.import_module('src.core.memory')
    # Подменяем глобальный путь MEMORY_DB_PATH в модуле
    monkeypatch.setattr(mem_mod, 'MEMORY_DB_PATH', str(memory_db_dir), raising=False)

    # Инстанцируем Memory (используем легкий режим — семантика/вектор может не собраться)
    m = mem_mod.Memory()
    # Сбросим timestamp чтобы не сработал cooldown
    m._last_backup_ts = 0.0

    # Вызываем backup
    m._attempt_backup_on_failure()

    backups_root = Path(os.path.abspath(os.path.join(os.path.dirname(mem_mod.__file__), '..', '..', 'memory_backups')))
    assert backups_root.exists(), 'memory_backups root missing'
    created = [p for p in backups_root.iterdir() if p.is_dir() and p.name.startswith('memory_db_backup_')]
    assert created, 'No backup directory created'
    # Проверяем что внутри нет sentinel файла (он удаляется перед rename)
    for b in created:
        assert not (b / 'INCOMPLETE').exists(), 'Sentinel should not persist after atomic rename'
