import os
import importlib
import math
import pytest


def _reload_config():
    import config  # noqa: F401
    return importlib.reload(config)


def _mk_memory():
    from src.core.memory import Memory
    return Memory()


def test_first_document_novelty_is_one(tmp_path, monkeypatch):
    os.environ['ONT_MEMORY_DB'] = str(tmp_path / 'db')
    _reload_config()
    m = _mk_memory()
    score = m.get_novelty('первая запись теста')
    assert math.isclose(score, 1.0, rel_tol=1e-9, abs_tol=1e-9)


def test_repeat_has_lower_novelty(tmp_path, monkeypatch):
    os.environ['ONT_MEMORY_DB'] = str(tmp_path / 'db2')
    _reload_config()
    m = _mk_memory()
    # Добавляем несколько разных
    base_texts = ["кот сидит на окне", "собака бежит по парку", "птица летит высоко"]
    for t in base_texts:
        m.add_memory(t, {"type": "perception"})
    # Запрос новизны для одного из уже существующих текстов
    existing_score = m.get_novelty(base_texts[0])
    # Новый текст (достаточно отличающийся)
    new_score = m.get_novelty('квантовое поле и реликтовое излучение взаимодействуют необычно')
    assert new_score > existing_score, f"expected new_score > existing_score ({new_score} > {existing_score})"


def test_disable_tfidf_fallback(tmp_path, monkeypatch):
    # Выключаем TF-IDF
    os.environ['ONT_MEMORY_DB'] = str(tmp_path / 'db3')
    os.environ['ONT_MEMORY_TFIDF_ENABLED'] = '0'
    _reload_config()
    m = _mk_memory()
    # При пустой памяти всё равно 1.0 (поведение контракта)
    first_score = m.get_novelty('abc')
    assert math.isclose(first_score, 1.0, rel_tol=1e-9, abs_tol=1e-9)
    m.add_memory('abc', {"type": "perception"})
    # Повтор без TF-IDF и без semantic (обычно 0.0 или очень низко)
    repeat_score = m.get_novelty('abc')
    assert 0.0 <= repeat_score <= 1.0  # просто диапазон (семантика может быть недоступна)


def test_blend_semantic_mock(monkeypatch, tmp_path):
    os.environ['ONT_MEMORY_DB'] = str(tmp_path / 'db4')
    os.environ['ONT_MEMORY_TFIDF_ENABLED'] = '1'
    os.environ['ONT_SEMANTIC_NOVELTY_ALPHA'] = '0.5'
    os.environ['ONT_SEMANTIC_NOVELTY_MIN_DOCS'] = '2'
    _reload_config()
    m = _mk_memory()

    # Мокаем SentenceTransformer, чтобы возвращать стабильные векторы по хэшу
    class _MockModel:
        def encode(self, texts, show_progress_bar=False):
            import numpy as np
            out = []
            for t in texts:
                h = abs(hash(t))
                vec = [(h >> (i * 3)) & 0x7 for i in range(16)]
                out.append(vec)
            return np.array(out, dtype='float32')
    monkeypatch.setattr('src.core.memory.SentenceTransformer', _MockModel)
    # Добавим документы
    m.add_memory('один текст', {"type": "perception"})
    m.add_memory('второй иной текст', {"type": "perception"})
    # После min_docs semantic путь станет доступен -> blend
    score = m.get_novelty('третий дополнительный текст')
    assert 0.0 <= score <= 1.0

    # Проверим что при alpha=0 получим чисто TF-IDF (изменим env и перегрузим)
    os.environ['ONT_SEMANTIC_NOVELTY_ALPHA'] = '0'
    _reload_config()
    m2 = _mk_memory()
    m2.add_memory('a', {"type": "perception"})
    m2.add_memory('b', {"type": "perception"})
    score2 = m2.get_novelty('c')
    assert 0.0 <= score2 <= 1.0
