"""[DEPRECATED PROXY]
Top-level compatibility proxy to `src.core.brain.Brain`.
Will be deprecated in stages (see `docs/DEPRECATION_PROXIES_README.md`).
Do not add new logic here; import real implementation via `from src.core.brain import Brain` instead.
"""
import warnings as _warnings
_issued = False
def _warn_once():  # pragma: no cover - trivial
    global _issued
    if not _issued:
        _warnings.warn(
            "Importing Brain from top-level 'brain.py' proxy is deprecated; use 'from src.core.brain import Brain'",
            DeprecationWarning,
            stacklevel=2,
        )
        _issued = True
_warn_once()
try:
    from src.core.brain import Brain, SaigaBrain  # type: ignore
except Exception:
    # Provide minimal stubs if import fails
    class Brain:
        def __init__(self, *args, **kwargs):
            pass

    class SaigaBrain(Brain):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
