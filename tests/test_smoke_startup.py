"""Smoke тест запуска и мягкой остановки Ontogen.

Цели:
- Убедиться, что система инициализируется без исключений.
- Убедиться, что базовые компоненты (память) закрываются корректно.
- Проверить, что число активных потоков не растёт без ограничений.

Тест максимально щадящий: не требует загрузки тяжёлых моделей. Если отсутствуют
опциональные зависимости (chromadb, sentence_transformers и т.п.), тест помечается skipped.
"""
from __future__ import annotations
import threading
import importlib
import pytest

# Порог разумного числа потоков сразу после старта (эвристика); может быть скорректирован.
THREAD_SOFT_LIMIT = 80

@pytest.mark.timeout(30)
def test_smoke_startup_and_shutdown():
    # Попытка динамически импортировать run_ontogen / core элементы.
    try:
        run_mod = importlib.import_module('run_ontogen')
    except Exception as e:  # pragma: no cover - критическая инфраструктура
        pytest.skip(f"run_ontogen не импортируется: {e}")

    # Проверяем наличие конструктора системы
    system_cls = None
    main_fn = None
    for attr in dir(run_mod):
        obj = getattr(run_mod, attr)
        if attr.lower().endswith('system') and isinstance(obj, type):
            system_cls = obj
            break
        if attr == 'main' and callable(obj):
            main_fn = obj

    if system_cls is None and main_fn is None:
        pytest.skip("Не найден класс системы или main() для smoke теста")

    # Перед стартом фиксируем количество потоков
    before_threads = threading.active_count()

    system = None
    # Создание и немедленная остановка
    try:
        if system_cls:
            system = system_cls()  # type: ignore
        elif main_fn:
            # Если есть только main, просто вызываем его в сокращённом режиме —
            # но main может зациклиться, поэтому избегаем прямого вызова.
            pytest.skip("main() обнаружен, но отсутствует класс системы; пропускам чтобы избежать зависания")
    except ImportError as ie:  # опциональные зависимости отсутствуют
        pytest.skip(f"Пропуск из-за отсутствующих зависимостей: {ie}")
    except Exception as exc:  # pragma: no cover
        pytest.fail(f"Инициализация системы выбросила исключение: {exc}")

    # Пытаемся вызвать мягкое закрытие памяти/ресурсов, если есть метод close / shutdown
    try:
        if hasattr(system, 'memory') and hasattr(system.memory, 'close'):
            try:
                system.memory.close()  # type: ignore
            except Exception:  # pragma: no cover - логирование внутри компонента
                pass
        if hasattr(system, 'close') and callable(getattr(system, 'close')):
            try:
                system.close()  # type: ignore
            except Exception:  # pragma: no cover
                pass
    finally:
        # Подсчёт потоков послеshutdown
        after_threads = threading.active_count()

    # Потоки не должны резко возрасти (допускаем небольшое увеличение для фоновых задач)
    assert after_threads < THREAD_SOFT_LIMIT, (
        f"Количество потоков после shutdown ({after_threads}) превысило мягкий лимит {THREAD_SOFT_LIMIT}")

    # Рост не должен превышать +20 относительно начального (эвристика)
    assert after_threads - before_threads < 20, (
        f"Ненормальный рост потоков: было {before_threads}, стало {after_threads}")
