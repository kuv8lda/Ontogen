import socket
import json
import sys

HOST='127.0.0.1'
PORT=5672

try:
    s = socket.create_connection((HOST, PORT), timeout=5)
    f = s.makefile('rwb')
    payload = json.dumps({'cmd': 'ping'}) + '\n'
    f.write(payload.encode('utf-8'))
    f.flush()
    resp = f.readline().decode('utf-8')
    print(resp.strip())
    s.close()
except Exception as e:
    print('ERROR', e)
    sys.exit(1)
