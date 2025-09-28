import os
import time
import sys
repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)
from src.core.saiga_persistent_client import PersistentClient

write_path = os.path.join(repo_root, 'logs', 'persistent_integration_write.log')
try:
    if os.path.exists(write_path):
        os.remove(write_path)
except Exception:
    pass

pc = PersistentClient(host='127.0.0.1', port=5006, timeout=5.0)
print('Pinging...')
print(pc.ping())
print('Generating with write...')
gen = pc.generate_with_write('Step test prompt', {'max_tokens': 5}, id='integration-test', write_path=write_path)
print('Generate response:', gen)

# wait a bit for file to be appended
for i in range(5):
    if os.path.exists(write_path) and os.path.getsize(write_path) > 0:
        break
    time.sleep(0.2)

print('Write file exists:', os.path.exists(write_path))
if os.path.exists(write_path):
    with open(write_path, 'r', encoding='utf-8', errors='replace') as f:
        data = f.read()
    print('--- FILE TAIL ---')
    print(data[-2000:])

print('Shutting down persistent helper...')
print(pc.shutdown())
