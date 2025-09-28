"""Standardized reason codes for surprisal acquisition paths.

These constants are used in structured events:
 - surprisal.unavailable
 - surprise.fallback (implicit reason backend_last_surprise)
 - update.surprise.error (service_exception)

Rationale: unify downstream analytics & avoid taxonomy drift.
"""
from __future__ import annotations

NO_SERVICE_BACKEND_EMPTY = 'no_service_and_backend_empty'
BACKEND_LAST_SURPRISE = 'backend_last_surprise'
MISSING_TOKENS = 'missing_tokens'
SERVICE_NO_VALUE = 'service_no_value'
SERVICE_EXCEPTION = 'service_exception'

# --- Provider internal -> external normalization mapping ---
# Provider (SurprisalProvider) reasons currently emitted:
#   ok, empty, invalid_logprobs, no_scores, exception
# We map them to stable external taxonomy for downstream analytics.
PROVIDER_REASON_MAP = {
    'ok': 'ok',  # passthrough success
    'empty': 'provider_empty',  # no tokens/logprobs provided
    'invalid_logprobs': 'provider_invalid_logprobs',  # filtered all NaN/inf
    'no_scores': 'provider_no_scores',  # no generation scores available
    'exception': 'provider_exception',  # unexpected error inside provider
}

def normalize_provider_reason(reason: str | None) -> str:
    """Return normalized external reason code for provider-level reason.

    If reason is unknown, returns 'provider_unknown'. Always returns a safe string.
    """
    try:
        if not reason:
            return 'provider_unknown'
        return PROVIDER_REASON_MAP.get(str(reason), 'provider_unknown')
    except Exception:  # pragma: no cover
        return 'provider_unknown'

__all__ = [
    'NO_SERVICE_BACKEND_EMPTY',
    'BACKEND_LAST_SURPRISE',
    'MISSING_TOKENS',
    'SERVICE_NO_VALUE',
    'SERVICE_EXCEPTION',
    'PROVIDER_REASON_MAP',
    'normalize_provider_reason',
]
