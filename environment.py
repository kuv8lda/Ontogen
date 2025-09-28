"""Top-level proxy to `src.core.environment.World` if present.

We declare `World` as Any first so static checkers don't treat the
runtime fallback class as a redefinition of the imported name.
"""
from typing import Any

# Expose a single name `World` to static checkers. We first declare the name
# as Any so that a runtime import or fallback class assignment does not
# trigger a "redefinition" error from mypy.
World: Any

try:
    # Import the runtime World implementation if available and assign to World.
    from src.core.environment import World as _World  # type: ignore
    World = _World
except Exception:
    # Fallback minimal stub for environments without core implementation.
    class _FallbackWorld:
        def __init__(self, *args, **kwargs):
            pass
    World = _FallbackWorld
