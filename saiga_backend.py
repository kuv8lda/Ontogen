"""Top-level proxy to `src.core.saiga_backend.SaigaBrain`.
"""
try:
    from src.core.saiga_backend import SaigaBrain  # type: ignore
except Exception:
    class SaigaBrain:
        def __init__(self, *args, **kwargs):
            pass
