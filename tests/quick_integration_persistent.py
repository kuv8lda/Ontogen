import subprocess, sys, time, os
from pathlib import Path
repo_root = Path(__file__).resolve().parents[1]
runner = repo_root / 'src' / 'core' / 'saiga_persistent_runner.py'
log = repo_root / 'logs' / 'saiga_persistent_integration.log'
# start persistent runner (dry) on port 5005
p = subprocess.Popen([sys.executable, str(runner), '--dry', '--port', '5005', '--log', str(log)])
try:
    time.sleep(1.0)
    # import SaigaBrain
    sys.path.insert(0, str(repo_root))
    from src.core.saiga_backend import SaigaBrain
    b = SaigaBrain(pretrained_path=str(repo_root / 'data' / 'pretrained' / 'model-q4_K.gguf'))
    # ensure env points to persistent helper
    os.environ['PERSISTENT_HELPER_HOST'] = '127.0.0.1'
    os.environ['PERSISTENT_HELPER_PORT'] = '5005'
    resp = b.think('Hello persistent', step_id='inttest1')
    print('Response:', resp)
    print('last_prefix_match_count=', b.last_prefix_match_count)
    print('Check persistent log tail in', log)
finally:
    try:
        p.terminate()
    except Exception:
        pass
    p.wait(timeout=5)
    print('Persistent runner exit', p.returncode)
