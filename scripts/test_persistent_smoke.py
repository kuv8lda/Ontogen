"""Smoke test: spawn persistent runner (dry), wait for port, ping and shutdown.

Usage: python scripts/test_persistent_smoke.py

This script is designed for local dev on Windows. It will:
 - spawn scripts/spawn_persistent_runner.py with --port 5672 --dry
 - wait until localhost:5672 is LISTENING (simple retry)
 - send ping JSON and expect ok response
 - send shutdown JSON
 - print PASS/FAIL
"""
import subprocess
import time
import socket
import json
import sys
import os

PORT = 5672
LOG = os.path.join('logs', 'smoke_spawn.log')

def spawn_runner():
    cmd = [sys.executable, 'src/core/saiga_persistent_runner.py', '--port', str(PORT), '--dry', '--log', LOG]
    print('Spawning:', cmd, '->', LOG)
    p = subprocess.Popen(cmd)
    return p

def wait_port(host, port, timeout=10.0):
    start = time.time()
    while time.time() - start < timeout:
        try:
            s = socket.create_connection((host, port), timeout=1.0)
            s.close()
            return True
        except Exception:
            time.sleep(0.2)
    return False

def ping(host, port):
    try:
        s = socket.create_connection((host, port), timeout=5)
        f = s.makefile('rwb')
        f.write((json.dumps({'cmd':'ping'}) + '\n').encode('utf-8'))
        f.flush()
        resp = f.readline().decode('utf-8')
        s.close()
        return resp
    except Exception as e:
        return None

def shutdown(host, port):
    try:
        s = socket.create_connection((host, port), timeout=5)
        f = s.makefile('rwb')
        f.write((json.dumps({'cmd':'shutdown'}) + '\n').encode('utf-8'))
        f.flush()
        resp = f.readline().decode('utf-8')
        s.close()
        return resp
    except Exception as e:
        return None

if __name__ == '__main__':
    p = spawn_runner()
    try:
        if not wait_port('127.0.0.1', PORT, timeout=10.0):
            print('FAIL: port not listening')
            p.terminate()
            sys.exit(2)
        print('Port listening; pinging...')
        r = ping('127.0.0.1', PORT)
        print('Ping response:', r)
        if not r or '"ok": true' not in r:
            print('FAIL: ping failed')
            p.terminate()
            sys.exit(3)
        print('Sending shutdown...')
        sresp = shutdown('127.0.0.1', PORT)
        print('Shutdown response:', sresp)
        print('PASS')
    finally:
        try:
            p.wait(timeout=2)
        except Exception:
            p.terminate()
