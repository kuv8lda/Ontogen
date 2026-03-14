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

@pytest.fixture()
def ontogen_system(monkeypatch, tmp_path):
	"""Lightweight OntogenSystem fixture for unit tests."""
	monkeypatch.setenv('ONT_MEMORY_DB', str(tmp_path / 'test_memory'))
	monkeypatch.setenv('ONT_METRICS_UNIFIED_ENABLE', '0')
	monkeypatch.setenv('ONT_FORCE_SAIGA', '0')
	try:
		from src.core.core import OntogenSystem
		return OntogenSystem()
	except Exception as e:
		pytest.skip(f"OntogenSystem unavailable: {e}")

def pytest_collection_modifyitems(config, items):
	"""Mark selected integration tests as slow."""
	slow_keywords = {"run_persistent_integration", "quick_integration_persistent"}
	for item in items:
		for kw in slow_keywords:
			if kw in str(item.fspath):
				item.add_marker(pytest.mark.slow)
