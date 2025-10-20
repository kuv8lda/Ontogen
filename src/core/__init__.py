"""Core package for Ontogen.

This file makes the directory a proper Python package so that relative imports
inside modules like core/core.py (e.g. `from .brain import Brain`) work when the
package is imported as `from core import core`.

We also re-export key symbols for convenience:
    from core import OntogenSystem

Long term we may split subpackages (memory, metrics, dynamics). Keep exports
minimal to avoid heavy side-effects during light tooling (mypy, quick tests).
"""
from __future__ import annotations

# Re-export OntogenSystem lazily to minimize import side effects when only
# typing or metadata is needed.
try:  # pragma: no cover - defensive
    from .core import OntogenSystem  # type: ignore
except Exception:  # pragma: no cover
    # Allow tools to import the package even if heavy deps fail; users then
    # explicitly import core.OntogenSystem when environment ready.
    OntogenSystem = None  # type: ignore

__all__ = [
    'OntogenSystem',
]
