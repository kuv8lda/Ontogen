import sys, os
from src.core.logging_bootstrap import get_logger

_log = get_logger()

_log.info('diagnostics.check_memory_import.cwd', cwd=os.getcwd())
_log.info('diagnostics.check_memory_import.file_exists', path='src/core/memory.py', exists=os.path.isfile(os.path.join('src','core','memory.py')))
_log.info('diagnostics.check_memory_import.sys_path_head', entries=sys.path[:5])
_log.info('diagnostics.check_memory_import.sys_path_empty_entry', present=('' in sys.path))
try:
    from src.core import memory as memory_mod
    _log.info('diagnostics.check_memory_import.import_success', file=getattr(memory_mod, '__file__', 'N/A'))
except Exception as e:
    import traceback
    _log.error('diagnostics.check_memory_import.import_failure', error=str(e))
    traceback.print_exc()
