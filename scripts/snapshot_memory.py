import os
import sys
import shutil
import os
import shutil
from datetime import datetime

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from config import MEMORY_DB_PATH

BACKUP_DIR = os.path.join(ROOT, 'backups')

def manual_snapshot():
    os.makedirs(BACKUP_DIR, exist_ok=True)
    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    target = os.path.join(BACKUP_DIR, f'memory_db_{ts}')
    if os.path.exists(MEMORY_DB_PATH):
        shutil.copytree(MEMORY_DB_PATH, target)
        print(f'Created manual snapshot: {target}')
    else:
        print('Memory DB path not found:', MEMORY_DB_PATH)

if __name__ == '__main__':
    manual_snapshot()
