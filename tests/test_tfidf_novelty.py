import os
import shutil
import tempfile
import pytest

from src.core.memory import Memory

pytestmark = pytest.mark.filterwarnings("ignore::DeprecationWarning")


def make_memory(tmp_path):
    mem_path = tmp_path / "memory_db"
    os.makedirs(mem_path, exist_ok=True)
    m = Memory(path=str(mem_path))
    return m


def test_novelty_empty_returns_one_for_first_doc(tmp_path):
    m = make_memory(tmp_path)
    score_before = m.get_novelty("hello world")
    assert pytest.approx(score_before, rel=0.01) == 1.0
    m.add_memory("hello world")
    score_after = m.get_novelty("hello world")
    # После добавления документа новизна для идентичного текста должна быть низкой
    assert 0.0 <= score_after <= 0.25


def test_novelty_diff_texts_higher(tmp_path):
    m = make_memory(tmp_path)
    base_texts = [
        "кот играет с клубком пряжи",
        "солнце встает над заснеженными горами",
        "глубокое синее море спокойно и тихо",
        "птицы поют на рассвете в саду"
    ]
    for t in base_texts:
        m.add_memory(t)
    # Похожий текст -> более низкая новизна
    similar_score = m.get_novelty("кот играет")
    # Совершенно другой текст -> вероятность большей дистанции
    novel_score = m.get_novelty("квантовые поля искривляют структуру вакуума")
    assert novel_score >= similar_score


def test_tfidf_rebuild_flag_cycle(tmp_path):
    m = make_memory(tmp_path)
    m.add_memory("первая запись")
    m.add_memory("вторая запись")
    # Форсируем запрос rebuild
    m.request_tfidf_rebuild()
    # Вызываем новизну чтобы потенциально триггернуть rebuild
    _ = m.get_novelty("третья запись")
    # Флаг может быть True (ожидает фон) или False (если успел перестроиться) — при любом раскладе индекс должен быть консистентным
    # Проверим, что compute_tfidf_novelty не падает
    val = m.compute_tfidf_novelty("что-то новое")
    assert 0.0 <= val <= 1.0


def test_low_novelty_skip(tmp_path, monkeypatch):
    # Установим высокий порог чтобы спровоцировать пропуск дубликата
    monkeypatch.setenv('ONT_MEMORY_STORE_MIN_NOVELTY', '0.9')
    m = make_memory(tmp_path)
    m.add_memory("повторяющийся текст")
    # Вторая попытка добавить идентичный текст с высоким порогом должна вернуть '' (skip)
    mem_id = m.add_memory("повторяющийся текст")
    assert mem_id == ''
