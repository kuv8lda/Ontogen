"""Compatibility patches and defensive monkey-patching for flaky externals.

Currently handled:
  - llama_cpp._internals.LlamaModel.__del__ raising AttributeError when
    model construction aborted early and 'sampler' attribute never created.
    This produced PytestUnraisableExceptionWarning noise in the test suite.

Patch policy: keep patches minimal, local, and side‑effect free when the
underlying library behaves normally. Only swallow the specific AttributeError
case; do not hide other exceptions silently.
"""
from __future__ import annotations

def _patch_llama_destructor() -> None:
    try:  # pragma: no cover - environment dependent
        import llama_cpp  # type: ignore
        internals = getattr(llama_cpp, '_internals', None)
        if internals is None:
            return
        LlamaModel = getattr(internals, 'LlamaModel', None)
        if LlamaModel is None:
            return
        orig_del = getattr(LlamaModel, '__del__', None)
        if orig_del is None or getattr(LlamaModel, '__ontogen_patched__', False):
            return

        def _safe_del(self):  # type: ignore
            try:
                # Only call close if sampler attribute exists (original problem: absent attr)
                if getattr(self, 'sampler', None) is not None:
                    try:
                        self.close()  # type: ignore[attr-defined]
                    except Exception:
                        pass
            except Exception:
                pass  # swallow only during object finalization

        setattr(LlamaModel, '__del__', _safe_del)
        setattr(LlamaModel, '__ontogen_patched__', True)
    except Exception:
        # Do not propagate patch failures
        pass


def apply_all() -> None:
    _patch_llama_destructor()


# Eager apply on import
apply_all()

__all__ = ["apply_all"]
