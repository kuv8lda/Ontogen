"""Lightweight client to talk to `saiga_persistent_runner.py` over localhost TCP.

Usage example:
  from core.saiga_persistent_client import PersistentClient
  c = PersistentClient(port=5005)
  c.ping()
  c.generate(prompt, gen_kwargs)
  c.shutdown()

This client opens a short TCP connection per command (simple, robust).
"""
from __future__ import annotations
import socket
import json
import os
from typing import Optional

class PersistentClient:
    def __init__(self, host: str = '127.0.0.1', port: int | None = None, timeout: float = 10.0):
        """If port is None, read from env PERSISTENT_HELPER_PORT or fallback to 5005."""
        self.host = host
        env_port = os.environ.get('PERSISTENT_HELPER_PORT')
        try:
            self.port = int(env_port) if env_port is not None else (int(port) if port is not None else 5005)
        except Exception:
            self.port = 5005
        self.timeout = timeout

    def _send(self, payload: dict) -> dict:
        # Dynamic gating logic:
        # 1. Explicit enable via ONT_ENABLE_PERSISTENT_CLIENT overrides everything.
        # 2. Disable if ONT_DISABLE_PERSISTENT_CLIENT is truthy (1,true,yes) OR running under pytest
        #    (detected by PYTEST_CURRENT_TEST) without explicit enable flag.
        disable_raw = os.environ.get('ONT_DISABLE_PERSISTENT_CLIENT', '')
        enable_raw = os.environ.get('ONT_ENABLE_PERSISTENT_CLIENT', '')
        truthy = {'1','true','yes','on','enable','enabled'}
        enable = enable_raw.lower() in truthy
        disable_env = disable_raw and disable_raw.lower() in truthy
        under_pytest = 'PYTEST_CURRENT_TEST' in os.environ
        if not enable and (disable_env or (under_pytest and not disable_env)):
            reason = 'ONT_DISABLE_PERSISTENT_CLIENT' if disable_env else 'auto_disabled_under_pytest'
            return {'ok': False, 'error': 'disabled', 'reason': reason}
        attempts = 2
        backoff = 0.15
        last_err = None
        for attempt in range(attempts):
            try:
                s = socket.create_connection((self.host, self.port), timeout=self.timeout)
                try:
                    s_file = s.makefile('rwb')
                    s_file.write((json.dumps(payload) + '\n').encode('utf-8'))
                    s_file.flush()
                    res_line = s_file.readline()
                    if not res_line:
                        return {'ok': False, 'error': 'no_response'}
                    try:
                        return json.loads(res_line.decode('utf-8', errors='replace'))
                    except Exception:
                        return {'ok': False, 'error': 'invalid_response', 'data': res_line.decode('utf-8', errors='replace')}
                finally:
                    try:
                        s.close()
                    except Exception:
                        pass
            except Exception as e:
                last_err = e
                # transient connection issues: wait a bit and retry
                time_sleep = backoff * (attempt + 1)
                try:
                    import time
                    time.sleep(time_sleep)
                except Exception:
                    pass
                continue
        # if we reach here, all attempts failed
        return {'ok': False, 'error': 'connection_failed', 'exception': str(last_err)}

    def ping(self) -> dict:
        return self._send({'cmd': 'ping'})

    def generate(self, prompt: str, gen_kwargs: Optional[dict] = None, id: Optional[str] = None) -> dict:
        payload = {'cmd': 'generate', 'prompt': prompt, 'gen_kwargs': gen_kwargs or {}, 'id': id}
        return self._send(payload)
    def generate_with_write(self, prompt: str, gen_kwargs: Optional[dict] = None, write_path: Optional[str] = None, id: Optional[str] = None, **kwargs) -> dict:
        """Request the persistent runner to generate and append any native stdout/stderr tail into write_path.

        write_path: absolute path where runner should append a short tail and fsync. If None, behaves like generate().
        """
        payload = {
            'cmd': 'generate',
            'prompt': prompt,
            'gen_kwargs': gen_kwargs or {},
            'id': id,
        }
        if write_path:
            payload['write_path'] = write_path
        return self._send(payload)

    def shutdown(self) -> dict:
        return self._send({'cmd': 'shutdown'})
