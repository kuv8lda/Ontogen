import subprocess
import sys
import time
import os
from pathlib import Path

repo_root = Path(__file__).resolve().parents[1]
runner = repo_root / 'src' / 'core' / 'saiga_persistent_runner.py'
log = repo_root / 'logs' / 'saiga_persistent_integration.log'

# Start runner in dry mode
cmd = [sys.executable, str(runner), '--dry', '--port', '5005', '--log', str(log)]
print('Starting persistent runner:', cmd)
proc = subprocess.Popen(cmd)
try:
    time.sleep(1.0)
    sys.path.insert(0, str(repo_root))
    # Import SaigaBrain
    from src.core.saiga_backend import SaigaBrain
    sb = SaigaBrain(pretrained_path=str(repo_root / 'data' / 'pretrained' / 'model-q4_K.gguf'))
    out_log = repo_root / 'logs' / 'saiga_full_stdout_integration_test.log'
    # Ensure empty
    try:
        if out_log.exists():
            out_log.unlink()
    except Exception:
        pass
    # Call think() which should attempt to use persistent helper and request write into the
    # automatically-created full_log_path. After think() returns, scan logs for the latest
    # saiga_full_stdout_*.log and check for the persistent tail marker.
    print('Calling SaigaBrain.think (dry persistent)')
    res = sb.think('Hello persistent test')
    print('think returned, last_prefix_match_count=', getattr(sb, 'last_prefix_match_count', None))
    time.sleep(0.5)
    # find latest saiga_full_stdout file
    latest = None
    try:
        cand = list((repo_root / 'logs').glob('saiga_full_stdout_*.log'))
        cand = sorted(cand, key=lambda p: p.stat().st_mtime, reverse=True)
        if cand:
            latest = cand[0]
    except Exception:
        latest = None
    appended = False
    if latest:
        try:
            with open(latest, 'r', encoding='utf-8', errors='replace') as f:
                txt = f.read()
                if 'PERSISTENT-TAIL' in txt or 'PersistentRunner' in txt or '--- PERSISTENT-TAIL START ---' in txt:
                    appended = True
        except Exception:
            appended = False
    print('Appended marker present in latest full_log=', appended, 'path=', latest)
    # Shutdown runner via client
    from src.core.saiga_persistent_client import PersistentClient
    # runner was started on port 5005 above; client must connect to the same port
    c = PersistentClient(port=5005)
    print('Shutdown:', c.shutdown())
    time.sleep(0.2)
finally:
    try:
        proc.terminate()
    except Exception:
        pass
    proc.wait(timeout=5)
    print('Runner exit', proc.returncode)
