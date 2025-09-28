import os
import pytest
import importlib

@pytest.fixture(autouse=True)
def _clean_env():
    snapshot = dict(os.environ)
    yield
    for k in list(os.environ.keys()):
        if k.startswith('ONT_'):
            os.environ.pop(k, None)
    for k, v in snapshot.items():
        if k not in os.environ:
            os.environ[k] = v
    importlib.reload(importlib.import_module('config'))

@pytest.fixture
def memory():
    from src.core.memory import Memory
    mem = Memory(collection_name='test_novelty')
    mem.clear_memory()
    yield mem
    mem.clear_memory()


def test_novelty_first_doc_is_one(memory):
    # Пустая память — новизна первого документа всегда 1.0
    val = memory.get_novelty('abc')
    assert val == pytest.approx(1.0, abs=1e-6)


def test_novelty_repeat_is_low(memory):
    memory.add_memory('hello world')
    val1 = memory.get_novelty('hello world')
    val2 = memory.get_novelty('hello world again')
    # Повтор идентичного текста — низкая новизна
    assert val1 < 0.2
    # Похожий, но не идентичный — выше, но не 1.0
    assert 0.0 < val2 < 1.0


def test_novelty_disabled_tfidf(memory):
    os.environ['ONT_MEMORY_TFIDF_ENABLED'] = '0'
    importlib.reload(importlib.import_module('config'))
    val = memory.get_novelty('something')
    # Без TF-IDF и semantic — fallback 1.0 если память пуста, иначе 0.0
    memory.add_memory('something')
    val2 = memory.get_novelty('something')
    assert val == pytest.approx(1.0, abs=1e-6)
    assert val2 == pytest.approx(0.0, abs=1e-6)


def test_skip_counters(memory):
    memory.clear_memory()
    memory.add_memory('repeat me')
    memory.add_memory('repeat me')  # identical_last
    memory.add_memory('repeat me')  # identical_last
    # Поднимем порог, чтобы вызвать low_novelty
    os.environ['ONT_MEMORY_STORE_MIN_NOVELTY'] = '0.99'
    importlib.reload(importlib.import_module('config'))
    memory.add_memory('repeat me again')  # low_novelty
    stats = memory.get_skip_stats()
    assert stats.get('identical_last', 0) >= 2
    assert stats.get('low_novelty', 0) >= 1
    # Проверим health_check агрегаты
    health = memory.health_check()
    assert 'skips_total' in health and health['skips_total'] >= 3
    assert 'skips_top' in health and isinstance(health['skips_top'], dict)
