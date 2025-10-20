"""Structured Error Envelope (T-P1-021)

Unified error format for ports: {event, error_type, transient, details_hash}.
Enables aggregation of identical errors and better diagnostics.

Usage:
    envelope = ErrorEnvelope.create(
        event='memory.tfidf.build_failed',
        error=exception,
        transient=True
    )
    logger.error(envelope.event, **envelope.to_dict())
"""
from __future__ import annotations
import hashlib
from typing import Any, Optional

class ErrorEnvelope:
    def __init__(self, event: str, error_type: str, transient: bool, 
                 details_hash: str, message: str, details: Optional[dict] = None):
        self.event = event
        self.error_type = error_type
        self.transient = transient
        self.details_hash = details_hash
        self.message = message
        self.details = details or {}
    
    @classmethod
    def create(cls, event: str, error: Exception, transient: bool = False,
               **extra_details) -> ErrorEnvelope:
        """Create envelope from exception"""
        error_type = type(error).__name__
        message = str(error)
        
        # Hash for aggregation (type + first 100 chars of message)
        hash_input = f"{error_type}:{message[:100]}"
        details_hash = hashlib.sha256(hash_input.encode()).hexdigest()[:16]
        
        details = {'error_class': error_type, **extra_details}
        
        return cls(
            event=event,
            error_type=error_type,
            transient=transient,
            details_hash=details_hash,
            message=message,
            details=details
        )
    
    def to_dict(self) -> dict:
        """Convert to dict for logging"""
        return {
            'error_type': self.error_type,
            'transient': self.transient,
            'details_hash': self.details_hash,
            'message': self.message,
            **self.details
        }
    
    def __repr__(self):
        return f"ErrorEnvelope(event={self.event}, type={self.error_type}, hash={self.details_hash})"

class ErrorAggregator:
    """Aggregates identical errors by hash"""
    def __init__(self):
        self._counts = {}  # hash -> count
        self._samples = {}  # hash -> first envelope
    
    def record(self, envelope: ErrorEnvelope) -> int:
        """Record error and return total count for this hash"""
        h = envelope.details_hash
        self._counts[h] = self._counts.get(h, 0) + 1
        if h not in self._samples:
            self._samples[h] = envelope
        return self._counts[h]
    
    def get_summary(self) -> dict:
        """Get aggregated summary"""
        return {
            h: {
                'count': self._counts[h],
                'event': self._samples[h].event,
                'error_type': self._samples[h].error_type,
                'transient': self._samples[h].transient,
                'sample_message': self._samples[h].message[:100]
            }
            for h in self._counts
        }
    
    def reset(self):
        """Clear all aggregated data"""
        self._counts.clear()
        self._samples.clear()

__all__ = ['ErrorEnvelope', 'ErrorAggregator']
