import os, sys
import pytest

# Guarantee project root on sys.path so tests using `from memory import Memory` (deprecated proxy) still work
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
	sys.path.insert(0, _root)

@pytest.fixture()
def mock_brain():
	"""Lightweight brain fixture returning a MockBrainAdapter instance.

	Use in tests to avoid loading heavy Saiga/transformers backends.
	"""
	try:
		from src.core.brain_adapters import MockBrainAdapter
		return MockBrainAdapter(responses=["ok"], surprise_sequence=[0.5])
	except Exception as e:
		pytest.skip(f"MockBrainAdapter unavailable: {e}")

# Mark selected integration tests (if present) as slow via collection modification.
def pytest_collection_modifyitems(config, items):
	slow_keywords = {"run_persistent_integration", "quick_integration_persistent"}
	for item in items:
		for kw in slow_keywords:
			if kw in str(item.fspath):
				item.add_marker(pytest.mark.slow)
