"""Helper: spawn the persistent runner subprocess, capture its stdout/stderr to a log,
and optionally restart it if it exits unexpectedly. Useful for long-running data collection.

Usage:
  python scripts/spawn_persistent_runner.py --port 5005 --log logs/persist.log --dry
"""
from __future__ import annotations
import subprocess
import time
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def spawn(port: int | None = None, log: str | None = None, dry: bool = False, autorestart: bool = False,
          wait_timeout: float = 30.0, wait_interval: float = 0.2):
    runner = ROOT / 'src' / 'core' / 'saiga_persistent_runner.py'
    # Determine effective port: explicit param or env var or 5005
    if port is None:
        import os
        try:
            port = int(os.environ.get('PERSISTENT_HELPER_PORT')) if os.environ.get('PERSISTENT_HELPER_PORT') else 5005
        except Exception:
            port = 5005
    cmd = [sys.executable, str(runner), '--port', str(port)]
    if dry:
        cmd.append('--dry')
    if log:
        log_path = Path(log)
    else:
        log_path = ROOT / 'logs' / f'spawn_persistent_{port}.log'

    while True:
        print(f"Spawning: {cmd} -> {log_path}")
        # ensure log dir exists
        log_path.parent.mkdir(parents=True, exist_ok=True)
        out_f = open(log_path, 'ab')
        # run child with unbuffered Python IO so prints appear in log immediately
        env = None
        try:
            import os as _os
            env = _os.environ.copy()
            env['PYTHONUNBUFFERED'] = '1'
        except Exception:
            env = None
        proc = subprocess.Popen(cmd, stdout=out_f, stderr=subprocess.STDOUT, env=env)
        print(f"Spawned pid={proc.pid}")
        try:
            out_f.write(f"[Spawn] Spawned pid={proc.pid}\n".encode('utf-8'))
            out_f.flush()
        except Exception:
            pass
        # If the caller passed a READY file via env, wait for it for up to 10s
        ready_file = None
        try:
            import os as _os
            ready_file = _os.environ.get('PERSISTENT_HELPER_READY_FILE')
        except Exception:
            ready_file = None
        if ready_file:
            waited = 0.0
            import os as _os2
            while waited < wait_timeout and not _os2.path.exists(ready_file) and proc.poll() is None:
                time.sleep(wait_interval)
                waited += wait_interval
            if _os2.path.exists(ready_file):
                msg = f"Ready file appeared: {ready_file}"
                print(msg)
                try:
                    out_f.write((msg + "\n").encode('utf-8'))
                    out_f.flush()
                except Exception:
                    pass
            else:
                msg = f"Ready file did not appear within {wait_timeout}s"
                print(msg)
                try:
                    out_f.write((msg + "\n").encode('utf-8'))
                    out_f.flush()
                except Exception:
                    pass

        # Otherwise, if a health port is set in env, wait for HTTP /health
        health_port = None
        try:
            import os as _os
            health_port = int(_os.environ.get('PERSISTENT_HELPER_HEALTH_PORT')) if _os.environ.get('PERSISTENT_HELPER_HEALTH_PORT') else None
        except Exception:
            health_port = None
        if health_port and not ready_file:
            import urllib.request as _ur
            waited = 0.0
            success = False
            url = f"http://127.0.0.1:{health_port}/health"
            while waited < wait_timeout and proc.poll() is None:
                try:
                    with _ur.urlopen(url, timeout=1) as resp:
                        body = resp.read().decode('utf-8', errors='replace')
                        msg = f"Health response: {body}"
                        print(msg)
                        try:
                            out_f.write((msg + "\n").encode('utf-8'))
                            out_f.flush()
                        except Exception:
                            pass
                        success = True
                        break
                except Exception:
                    time.sleep(wait_interval)
                    waited += wait_interval
            if success:
                msg = f"HTTP health endpoint is up at {url}"
                print(msg)
                try:
                    out_f.write((msg + "\n").encode('utf-8'))
                    out_f.flush()
                except Exception:
                    pass
            else:
                msg = f"HTTP health endpoint did not respond within {wait_timeout}s at {url}"
                print(msg)
                try:
                    out_f.write((msg + "\n").encode('utf-8'))
                    out_f.flush()
                except Exception:
                    pass
        # If detach is requested via autorestart=="detach" (internal shim), return immediately
        # (we also support a normal autorestart boolean for restarts)
        if autorestart == 'detach':
            try:
                out_f.write((f"[Spawn] Detach return pid={proc.pid}\n").encode('utf-8'))
                out_f.flush()
            except Exception:
                pass
            out_f.close()
            return proc.pid

        # tail the log file and stream new lines to console while the process runs
        try:
            with open(log_path, 'r', encoding='utf-8', errors='replace') as rf:
                # seek to end to only show new output
                rf.seek(0, 2)
                while True:
                    if proc.poll() is not None:
                        break
                    line = rf.readline()
                    if line:
                        print(line, end='')
                    else:
                        time.sleep(0.1)
                # read remaining
                for line in rf:
                    print(line, end='')
        except KeyboardInterrupt:
            try:
                proc.terminate()
            except Exception:
                pass
            proc.wait()
        finally:
            try:
                out_f.close()
            except Exception:
                pass

        rc = proc.poll()
        print(f"Runner exited with {rc}")
        try:
            out_f.write((f"[Spawn] Runner exited with {rc}\n").encode('utf-8'))
            out_f.flush()
        except Exception:
            pass
        if not autorestart:
            return rc
        print("Restarting in 1s...")
        time.sleep(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=None, help='Port to spawn runner on. If not provided, reads PERSISTENT_HELPER_PORT or defaults to 5005')
    parser.add_argument('--log', default=None)
    parser.add_argument('--ready-file', default=None, help='Optional path to wait for readiness marker written by runner')
    parser.add_argument('--health-port', type=int, default=None, help='Optional HTTP health port to wait for (127.0.0.1:<port>/health)')
    parser.add_argument('--dry', action='store_true')
    parser.add_argument('--autorestart', action='store_true')
    parser.add_argument('--wait-timeout', type=float, default=30.0, help='How long (s) to wait for ready-file or health before giving up')
    parser.add_argument('--wait-interval', type=float, default=0.2, help='Polling interval (s) when waiting for ready-file or health')
    args = parser.parse_args()
    # export ready-file into child's env if provided so it can write it
    if args.ready_file:
        import os as _os
        _os.environ['PERSISTENT_HELPER_READY_FILE'] = args.ready_file
    if args.health_port:
        import os as _os
        _os.environ['PERSISTENT_HELPER_HEALTH_PORT'] = str(args.health_port)
    raise SystemExit(spawn(args.port, args.log, args.dry, args.autorestart, wait_timeout=args.wait_timeout, wait_interval=args.wait_interval))
