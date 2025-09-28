import subprocess
import sys
import time
import os
from pathlib import Path

repo_root = Path(__file__).resolve().parents[1]
runner = repo_root / 'src' / 'core' / 'saiga_persistent_runner.py'
log = repo_root / 'logs' / 'saiga_persistent_test.log'

# Start runner in dry mode
cmd = [sys.executable, str(runner), '--dry', '--port', '5006', '--log', str(log)]
print('Starting persistent runner:', cmd)
proc = subprocess.Popen(cmd)
try:
    time.sleep(1.0)
    # client test
    import sys
    sys.path.insert(0, str(repo_root))
    from src.core.saiga_persistent_client import PersistentClient
    c = PersistentClient(port=5006)
    print('Ping:', c.ping())
    r = c.generate('Hello persistent', {'max_tokens': 5}, id='test1')
    print('Generate response len:', len(r.get('repr',''))) 
    print('Shutdown:', c.shutdown())
    time.sleep(0.5)
finally:
    try:
        proc.terminate()
    except Exception:
        pass
    proc.wait(timeout=5)
    print('Runner exit', proc.returncode)
