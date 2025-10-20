"""Unified Metrics Emitter (schema v1)

Purpose:
  Emit an atomic per-step snapshot of key internal + generation metrics into
  JSONL (always when enabled) and optionally CSV (behind a secondary flag).

Design goals:
  - Append-only, resilient to partial failures (fail-soft: skip record not crash).
  - Minimal overhead: buffered file handles, newline-delimited JSON.
  - Schema versioned (SCHEMA_VERSION constant) for forward evolution.
  - Validates/clamps normalized fields into [0,1] before writing.

Usage:
  emitter = MetricsEmitter(enabled=True, csv_enabled=False)
  emitter.emit(step=42, novelty=0.13, sentiment=-0.1, curiosity=0.51, surprise=0.42,
               trust=0.55, valence=0.48, arousal=0.31, mood=0.50,
               dopamine_spike=0.0, mapping_version='v2', prediction_error=0.37,
               gen_params={'temperature':0.7,'top_p':0.9}, state_before={...}, state_after={...})

Fields (schema v1):
  step: int | None
  ts: iso8601 timestamp (UTC) for ordering beyond step
  novelty, sentiment, curiosity, surprise, trust, valence, arousal, mood, dopamine_spike: float [0,1]
  mapping_version: str | None
  prediction_error: float [0,1]
  gen_params: shallow subset of generation parameters (temperature, top_p, top_k, presence_penalty, frequency_penalty if available)
  state_before/state_after: minimal state snapshots (subset) for delta reasoning
  metrics_schema_version: int

Failure handling:
  - Any exception during emit logs (if struct logger provided) and returns.
  - Per-field coercion: non-float -> attempts float(); on failure -> None; clamped.

Thread-safety:
  - Simple: assumes single-threaded emit from main loop; could add lock if needed later.
"""
from __future__ import annotations
import os, json, csv, time, datetime, threading
from typing import Optional, Dict, Any

NORMALIZED_KEYS = (
    'novelty','sentiment','curiosity','surprise','trust','valence','arousal','mood','dopamine_spike','prediction_error'
)
# Schema version (semver-like): MAJOR.MINOR.PATCH
# MAJOR: breaking changes (field removal, type change)
# MINOR: backward-compatible additions (new optional fields)
# PATCH: documentation/formatting fixes
# Current: 1 (initial schema, Iteration A)
SCHEMA_VERSION = 1

class MetricsEmitter:
    def __init__(self, base_dir: str = 'logs', jsonl_name: str = 'metrics_state.jsonl',
                 csv_name: str = 'metrics_state.csv', enabled: bool = False, csv_enabled: bool = False,
                 struct_logger=None):
        self.enabled = enabled
        self.csv_enabled = csv_enabled and enabled
        self._struct = struct_logger
        self.base_dir = base_dir
        self.jsonl_path = os.path.join(base_dir, jsonl_name)
        self.csv_path = os.path.join(base_dir, csv_name)
        self._csv_header_written = False
        self._csv_field_order = [
            'ts','step','novelty','sentiment','curiosity','surprise','trust','valence','arousal','mood','dopamine_spike',
            'prediction_error','mapping_version','metrics_schema_version','gen_params'
        ]
        # lazy open handles
        self._jsonl_handle = None
        self._csv_handle = None
        self._csv_writer = None
        try:
            if self.enabled:
                os.makedirs(self.base_dir, exist_ok=True)
        except Exception:
            pass
        self._lock = threading.Lock()

    def close(self):  # pragma: no cover - simple resource cleanup
        try:
            if self._jsonl_handle:
                self._jsonl_handle.close()
        except Exception:
            pass
        try:
            if self._csv_handle:
                self._csv_handle.close()
        except Exception:
            pass

    # --- helpers ---
    def _coerce_norm(self, v):
        if v is None:
            return None
        try:
            f = float(v)
        except Exception:
            return None
        if f < 0.0: f = 0.0
        if f > 1.0: f = 1.0
        return f

    def emit(self, *, step: Optional[int], novelty: Any=None, sentiment: Any=None, curiosity: Any=None,
             surprise: Any=None, trust: Any=None, valence: Any=None, arousal: Any=None, mood: Any=None,
             dopamine_spike: Any=None, mapping_version: Optional[str]=None, prediction_error: Any=None,
             gen_params: Optional[Dict[str, Any]]=None, state_before: Optional[Dict[str, Any]]=None,
             state_after: Optional[Dict[str, Any]]=None) -> None:
        if not self.enabled:
            return
        ts = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z')
        row = {
            'ts': ts,
            'step': step,
            'mapping_version': mapping_version,
            'metrics_schema_version': SCHEMA_VERSION,  # Always emit current version
        }
        for k in NORMALIZED_KEYS:
            val = locals().get(k)
            row[k] = self._coerce_norm(val)
        # Sub-select generation params subset to keep row small
        compact_gen = {}
        if isinstance(gen_params, dict):
            for gk in ('temperature','top_p','top_k','presence_penalty','frequency_penalty'):  # stable subset
                if gk in gen_params:
                    try:
                        compact_gen[gk] = gen_params[gk]
                    except Exception:
                        pass
        row['gen_params'] = compact_gen or None
        # Provide state snapshots only if given
        if state_before:
            row['state_before'] = {k: row.get(k) if k in NORMALIZED_KEYS else v for k,v in state_before.items() if k in ('trust','valence','curiosity','mood')}
        if state_after:
            row['state_after'] = {k: row.get(k) if k in NORMALIZED_KEYS else v for k,v in state_after.items() if k in ('trust','valence','curiosity','mood')}
        # Write JSONL and optional CSV
        try:
            with self._lock:
                if self._jsonl_handle is None:
                    self._jsonl_handle = open(self.jsonl_path,'a',encoding='utf-8')
                self._jsonl_handle.write(json.dumps(row, ensure_ascii=False)+"\n")
                self._jsonl_handle.flush()
                if self.csv_enabled:
                    if self._csv_handle is None:
                        self._csv_handle = open(self.csv_path,'a',newline='',encoding='utf-8')
                        self._csv_writer = csv.writer(self._csv_handle)
                    if not self._csv_header_written:
                        self._csv_writer.writerow(self._csv_field_order)
                        self._csv_header_written = True
                    csv_row = [row.get(h,'') for h in self._csv_field_order]
                    self._csv_writer.writerow(csv_row)
                    self._csv_handle.flush()
        except Exception as e:  # noqa: BLE001
            try:
                if self._struct:
                    self._struct.warning('metrics.unified.emit_error', err=str(e))
            except Exception:
                pass

__all__ = ['MetricsEmitter','SCHEMA_VERSION']
