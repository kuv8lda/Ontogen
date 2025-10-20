"""Logging Noise Budget Guard (T-P1-020)

Prevents log degradation from excessive event emission by tracking per-category
rates and emitting warnings when thresholds are exceeded.

Usage:
    guard = LoggingNoiseGuard()
    guard.check('memory.tfidf.rebuild')  # Returns True if within budget
    guard.report()  # Periodic summary
"""
from __future__ import annotations
import time
from typing import Dict, Optional
from collections import defaultdict

class LoggingNoiseGuard:
    def __init__(self, window_sec: float = 60.0, max_events_per_window: int = 100,
                 struct_logger=None):
        """
        Args:
            window_sec: Rolling window size in seconds
            max_events_per_window: Max events per category per window
            struct_logger: Optional structured logger for warnings
        """
        self.window_sec = window_sec
        self.max_events = max_events_per_window
        self._struct = struct_logger
        self._counters: Dict[str, list] = defaultdict(list)  # category -> [timestamps]
        self._violations: Dict[str, int] = defaultdict(int)  # category -> violation count
        self._last_report = time.time()
    
    def check(self, category: str) -> bool:
        """Check if event is within budget. Returns True if allowed."""
        now = time.time()
        
        # Clean old timestamps outside window
        cutoff = now - self.window_sec
        self._counters[category] = [ts for ts in self._counters[category] if ts > cutoff]
        
        # Check budget
        current_count = len(self._counters[category])
        if current_count >= self.max_events:
            self._violations[category] += 1
            
            # Emit warning (rate-limited: only on first violation in window)
            if self._violations[category] == 1:
                try:
                    if self._struct:
                        self._struct.warning('logging.noise.budget_exceeded',
                                           category=category,
                                           count=current_count,
                                           limit=self.max_events,
                                           window_sec=self.window_sec)
                except Exception:
                    pass
            return False
        
        # Within budget
        self._counters[category].append(now)
        return True
    
    def report(self, force: bool = False, report_interval_sec: float = 300.0) -> Optional[Dict]:
        """Generate periodic summary report. Returns dict if emitted, None otherwise."""
        now = time.time()
        if not force and (now - self._last_report) < report_interval_sec:
            return None
        
        self._last_report = now
        
        # Aggregate stats
        summary = {}
        for category, timestamps in self._counters.items():
            cutoff = now - self.window_sec
            recent = [ts for ts in timestamps if ts > cutoff]
            summary[category] = {
                'count': len(recent),
                'limit': self.max_events,
                'violations': self._violations.get(category, 0),
                'utilization': round(len(recent) / self.max_events, 2) if self.max_events > 0 else 0.0
            }
        
        if summary:
            try:
                if self._struct:
                    self._struct.info('logging.noise.report', summary=summary)
            except Exception:
                pass
        
        return summary if summary else None
    
    def reset(self):
        """Reset all counters (for testing)"""
        self._counters.clear()
        self._violations.clear()
        self._last_report = time.time()

__all__ = ['LoggingNoiseGuard']
