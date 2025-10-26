import tempfile
import shutil
import pytest

from src.core.memory import Memory, TfidfVectorizer
import config as cfg


@pytest.mark.skipif(TfidfVectorizer is None, reason='sklearn not available')
def test_tfidf_defer_streak_resets(monkeypatch):
    """Проверяет что:
    1) При жёстком ограничении MEMORY_TFIDF_MAX_TOTAL_CHARS rebuild откладывается (defer), streak растёт.
    2) После снятия ограничения и последующего успешного `_build_tfidf_index` streak сбрасывается в 0,
       `_needs_tfidf_rebuild` становится False и векторизатор появляется.
    Тест не полагается на фоновые воркеры: вызывает приватный метод напрямую, чтобы быть детерминированным.
    """
    # Настраиваем конфиг на форсированный defer из-за размера
    monkeypatch.setattr(cfg, 'MEMORY_TFIDF_ENABLED', True, raising=False)
    monkeypatch.setattr(cfg, 'MEMORY_TFIDF_MIN_DOCS', 1, raising=False)
    monkeypatch.setattr(cfg, 'MEMORY_TFIDF_MAX_TOTAL_CHARS', 10, raising=False)  # очень маленький лимит
    monkeypatch.setattr(cfg, 'MEMORY_TFIDF_BUILD_TIMEOUT_HEURISTIC', 0, raising=False)
    monkeypatch.setattr(cfg, 'MEMORY_TFIDF_PERF_DIV', 1000.0, raising=False)
    # Убираем sampling/max_docs чтобы не влияли
    monkeypatch.setattr(cfg, 'MEMORY_TFIDF_SAMPLING_DOCS', 0, raising=False)
    monkeypatch.setattr(cfg, 'MEMORY_TFIDF_MAX_DOCS', 0, raising=False)
    # Создаём временное хранилище
    tmpdir = tempfile.mkdtemp(prefix='ontogen_tfidf_defer_')
    try:
        m = Memory(path=tmpdir)
        # Добавляем пару документов — суммарная длина превысит лимит 10 символов
        m.add_memory('first document')
        # Первая попытка сборки должна быть отложена (из-за MAX_TOTAL_CHARS)
        m._build_tfidf_index()
        streak_after_first = getattr(m, '_tfidf_consecutive_defer', 0)
        assert streak_after_first >= 1, f'Ожидался defer streak >=1, получен {streak_after_first}'
        assert getattr(m, '_needs_tfidf_rebuild', False) is True, 'Флаг rebuild должен остаться True после defer'
        # Добавляем второй документ
        m.add_memory('second text')
        # Снимаем ограничение по размеру и повторяем
        monkeypatch.setattr(cfg, 'MEMORY_TFIDF_MAX_TOTAL_CHARS', 0, raising=False)
        m._build_tfidf_index()
        # Успешный rebuild должен сбросить streak и флаг
        assert getattr(m, '_tfidf_consecutive_defer', 0) == 0, 'Streak не сброшен после успешного rebuild'
        assert getattr(m, '_needs_tfidf_rebuild', False) is False, 'Флаг _needs_tfidf_rebuild не сброшен'
        # Векторизатор и матрица должны быть проинициализированы (docs >= min_docs)
        assert m._tfidf_vectorizer is not None and m._tfidf_matrix is not None, 'TF-IDF индекс не построен'
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)
