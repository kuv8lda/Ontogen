import urllib.request
from time import sleep
import sys

try:
    with urllib.request.urlopen('http://127.0.0.1:5673/health', timeout=3) as r:
        print('HEALTH ->', r.read().decode())
except Exception as e:
    print('HEALTH -> ERROR:', e)

from src.core.saiga_persistent_client import PersistentClient
c = PersistentClient(port=5672)
print('PING ->', c.ping())
print('GEN ->', c.generate_with_write('hello', write_path='logs/saiga_full_stdout_test.log'))
