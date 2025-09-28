import sys
import os
import json
import threading
from datetime import datetime, timezone
from typing import Any, Mapping, Callable, Optional
from src.core.ports import LoggingPort

class ConsoleLoggingAdapter(LoggingPort):
    def __init__(self, redactor: Optional[Callable[[dict], dict]] = None):
        self.redactor = redactor

    def log_metric_row(self, row: Mapping[str, Any]) -> None:
        self._emit_json({"type": "metric", **dict(row)})

    def log_dynamics_row(self, row: Mapping[str, Any]) -> None:
        self._emit_json({"type": "dynamics", **dict(row)})

    def debug(self, msg: str, *args: Any, **kwargs: Any) -> None:
        self._emit_json({"level": "DEBUG", "msg": msg, "args": args, **kwargs})

    def info(self, msg: str, *args: Any, **kwargs: Any) -> None:
        self._emit_json({"level": "INFO", "msg": msg, "args": args, **kwargs})

    def warning(self, msg: str, *args: Any, **kwargs: Any) -> None:
        self._emit_json({"level": "WARNING", "msg": msg, "args": args, **kwargs})

    def error(self, msg: str, *args: Any, **kwargs: Any) -> None:
        self._emit_json({"level": "ERROR", "msg": msg, "args": args, **kwargs})

    def _emit_json(self, event: dict) -> None:
        if self.redactor:
            event = self.redactor(event)
        try:
            print(json.dumps(event, ensure_ascii=False), file=sys.stdout)
        except Exception as e:
            print(f"[LoggingAdapter ERROR] {e}", file=sys.stderr)


class FileLoggingAdapter(LoggingPort):
    """Простой файловый адаптер c JSONL событиями и ротацией по размеру.

    Особенности:
    - Потокобезопасность (RLock)
    - Ротация по max_bytes с backup_count (classic .1 .2 ... схема)
    - Директория настраивается через env ONT_LOG_DIR или параметром base_dir
    - Минимум системных вызовов: fsync каждые fsync_every записей (по умолчанию 0 = не fsync)
    - Формат строки: JSON c полями time, level/type, msg/row
    - Опциональный redactor(dict)->dict до сериализации
    """

    def __init__(
        self,
        base_dir: Optional[str] = None,
        filename: str = 'events.log',
        max_bytes: int = 5_000_000,
        backup_count: int = 5,
        redactor: Optional[Callable[[dict], dict]] = None,
        encoding: str = 'utf-8',
        fsync_every: int = 0,
    ):
        self.base_dir = base_dir or os.getenv('ONT_LOG_DIR') or 'logs'
        self.filename = filename
        self.max_bytes = max(100_000, int(max_bytes))  # защитный нижний предел
        self.backup_count = max(1, int(backup_count))
        self.redactor = redactor
        self.encoding = encoding
        self._lock = threading.RLock()
        self._fh: Optional[Any] = None
        self._write_count = 0
        self._fsync_every = max(0, int(fsync_every))
        os.makedirs(self.base_dir, exist_ok=True)

    # --- Public API (LoggingPort) ---
    def log_metric_row(self, row: Mapping[str, Any]) -> None:
        self._emit_json({"type": "metric", **dict(row)})

    def log_dynamics_row(self, row: Mapping[str, Any]) -> None:
        self._emit_json({"type": "dynamics", **dict(row)})

    def debug(self, msg: str, *args: Any, **kwargs: Any) -> None:
        self._emit_json({"level": "DEBUG", "msg": msg, "args": args, **kwargs})

    def info(self, msg: str, *args: Any, **kwargs: Any) -> None:
        self._emit_json({"level": "INFO", "msg": msg, "args": args, **kwargs})

    def warning(self, msg: str, *args: Any, **kwargs: Any) -> None:
        self._emit_json({"level": "WARNING", "msg": msg, "args": args, **kwargs})

    def error(self, msg: str, *args: Any, **kwargs: Any) -> None:
        self._emit_json({"level": "ERROR", "msg": msg, "args": args, **kwargs})

    # --- Internal helpers ---
    def _current_path(self) -> str:
        return os.path.join(self.base_dir, self.filename)

    def _open(self) -> None:
        if self._fh is None:
            self._fh = open(self._current_path(), 'a', encoding=self.encoding)

    def _should_rotate(self) -> bool:
        try:
            path = self._current_path()
            if not os.path.exists(path):
                return False
            size = os.path.getsize(path)
            return size >= self.max_bytes
        except Exception:
            return False

    def _rotate(self) -> None:
        try:
            if self._fh:
                try:
                    self._fh.close()
                except Exception:
                    pass
                self._fh = None
            # rotate existing backups downward
            for idx in range(self.backup_count - 1, 0, -1):
                src = f"{self._current_path()}.{idx}"
                dst = f"{self._current_path()}.{idx+1}"
                if os.path.exists(src):
                    try:
                        if idx + 1 > self.backup_count:
                            # remove overflow (defensive)
                            try:
                                os.remove(src)
                            except Exception:
                                pass
                        else:
                            os.replace(src, dst)
                    except Exception:
                        pass
            # rotate base file to .1
            base = self._current_path()
            if os.path.exists(base):
                try:
                    os.replace(base, f"{base}.1")
                except Exception:
                    pass
        except Exception:
            pass
        finally:
            # reopen new base file
            try:
                self._fh = open(self._current_path(), 'a', encoding=self.encoding)
            except Exception:
                self._fh = None

    def _emit_json(self, event: dict) -> None:
        with self._lock:
            if self.redactor:
                try:
                    event = self.redactor(event)
                except Exception:
                    pass
            # enrich with timestamp if absent
            event.setdefault('time', datetime.now(timezone.utc).isoformat())
            line: str
            try:
                line = json.dumps(event, ensure_ascii=False)
            except Exception as e:
                # fallback to minimal safe representation
                line = json.dumps({'level': 'ERROR', 'msg': 'serialization_failed', 'err': str(e)})
            try:
                self._open()
                if self._fh is None:
                    # silent drop if file can't be opened
                    return
                self._fh.write(line + '\n')
                self._write_count += 1
                # flush (always) for durability; fsync optionally
                try:
                    self._fh.flush()
                except Exception:
                    pass
                if self._fsync_every and (self._write_count % self._fsync_every == 0):
                    try:
                        os.fsync(self._fh.fileno())
                    except Exception:
                        pass
                if self._should_rotate():
                    self._rotate()
            except Exception:
                # last resort: print to stderr to avoid total silence
                try:
                    print(f"[FileLoggingAdapter ERROR] {event}", file=sys.stderr)
                except Exception:
                    pass

__all__ = ['ConsoleLoggingAdapter', 'FileLoggingAdapter']
