"""I/O утилиты для безопасной и устойчивой работы с файлами.

Функции:
 - atomic_write(path, data, mode='w', encoding='utf-8'): запись через временный файл.
 - ensure_rotated_csv(path, max_bytes): если размер превышен, возвращает новый путь с суффиксом.

Замечания по устойчивости:
 - Atomic write предотвращает появление частично записанных файлов при сбое.
 - Ротация по размеру защищает от неконтролируемого роста логов.
"""
from __future__ import annotations

import os
import tempfile
import time
from typing import Optional

def atomic_write(path: str, data: str, mode: str = 'w', encoding: Optional[str] = 'utf-8') -> None:
    """Атомарно записывает строку в файл.

    Создаёт временный файл в той же директории и затем делает os.replace.
    Безопасно при сбоях: исходный файл остаётся цел до завершения операции.
    """
    directory = os.path.dirname(os.path.abspath(path)) or '.'
    os.makedirs(directory, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix='._tmp_', dir=directory)
    try:
        with os.fdopen(fd, mode, encoding=encoding) as fh:  # type: ignore[arg-type]
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, path)
    finally:
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except Exception:
            pass

def ensure_rotated_csv(path: str, max_bytes: int) -> str:
    """Проверяет размер CSV файла и при превышении max_bytes начинает новый.

    Возвращает путь (оригинальный или новый с timestamp). max_bytes<=0 => без ротации.
    """
    if max_bytes <= 0:
        return path
    try:
        if os.path.exists(path) and os.path.getsize(path) >= max_bytes:
            base, ext = os.path.splitext(path)
            ts = time.strftime('%Y%m%d_%H%M%S')
            new_path = f"{base}_{ts}{ext or '.csv'}"
            return new_path
    except Exception:
        pass
    return path
