"""Top-level proxy to `src.core.behavior.BehaviorManager`.
"""
try:
    from src.core.behavior import BehaviorManager  # type: ignore
except Exception:
    class BehaviorManager:
        def __init__(self, *args, **kwargs):
            pass
