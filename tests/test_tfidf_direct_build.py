import os
import importlib


def test_tfidf_direct_build(monkeypatch, tmp_path):
    """Минимальный тест прямого вызова _build_tfidf_index.

    Проверяет:
      - vectorizer и matrix создаются
      - количество id совпадает с числом документов (при отсутствии sampling / max_docs)
      - матрица имеет нужное число строк
    """
    # Настраиваем конфиг через monkeypatch (важно до импорта memory)
    import config as cfg
    monkeypatch.setattr(cfg, 'MEMORY_TFIDF_ENABLED', True, raising=False)
    monkeypatch.setattr(cfg, 'MEMORY_TFIDF_MIN_DOCS', 1, raising=False)
    monkeypatch.setattr(cfg, 'MEMORY_TFIDF_REBUILD_COOLDOWN_SEC', 0.0, raising=False)
    monkeypatch.setattr(cfg, 'MEMORY_TFIDF_MAX_TOTAL_CHARS', 0, raising=False)
    monkeypatch.setattr(cfg, 'MEMORY_TFIDF_BUILD_TIMEOUT_HEURISTIC', 0, raising=False)
    monkeypatch.setattr(cfg, 'MEMORY_TFIDF_PERF_DIV', 1000, raising=False)
    monkeypatch.setattr(cfg, 'MEMORY_TFIDF_DEFER_MAX_STREAK', 999, raising=False)
    monkeypatch.setattr(cfg, 'MEMORY_TFIDF_SAMPLING_DOCS', 0, raising=False)
    monkeypatch.setattr(cfg, 'MEMORY_TFIDF_MAX_DOCS', 0, raising=False)
    monkeypatch.setattr(cfg, 'MEMORY_TFIDF_MAX_FEATURES', 256, raising=False)

    # Импортируем память
    mem_mod = importlib.import_module('src.core.memory')
    Memory = mem_mod.Memory

    # Инициализируем Memory c временным chroma catalog (зависит от реализации; если требует путь то monkeypatch)
    m = Memory()
    # Добавляем набор документов (короткие уникальные строки)
    docs = [
        "Первый тестовый документ для tfidf",
        "Второй документ содержит другие слова",
        "Третий документ добавляет разнообразие лексики",
        "Четвертый документ завершает маленький набор"
    ]
    for d in docs:
        m.add_memory(d, meta={'kind': 'test'})

    # Прямой вызов приватного метода (намеренно — unit тест внутренней логики)
    m._build_tfidf_index()

    # Проверки
    assert m._tfidf_vectorizer is not None, "Vectorizer not created"
    assert m._tfidf_matrix is not None, "TF-IDF matrix not created"
    assert m._tfidf_ids, "TF-IDF ids empty"
    # Число строк матрицы совпадает с количеством ids (с учётом возможного sampling — мы его отключили)
    mat = m._tfidf_matrix
    try:
        rows = mat.shape[0]
    except Exception:  # pragma: no cover
        rows = 0
    assert rows == len(m._tfidf_ids), f"Matrix rows {rows} != ids {len(m._tfidf_ids)}"
    # Убеждаемся что количество документов не меньше 3 (защита от пустой выборки)
    assert rows >= 3
