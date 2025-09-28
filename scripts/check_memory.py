import sys
from pathlib import Path

# Добавим корень проекта в sys.path для корректного импорта пакета src
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.core.memory import Memory


m = Memory()
print('has retrieve_memories =', hasattr(m, 'retrieve_memories'))
# печатаем только ключевые имена
print([name for name in dir(m) if not name.startswith('__')])
