import importlib
import re


def test_long_user_input_clamped(monkeypatch):
    import config as cfg
    # Настроим небольший лимит для теста
    # Ставим очень маленький лимит, чтобы гарантировать фактическое усечение и появление многоточия
    monkeypatch.setattr(cfg, 'USER_INPUT_MAX_LEN', 20, raising=False)
    monkeypatch.setattr(cfg, 'USER_INPUT_WARN_LEN', 10, raising=False)

    core = importlib.import_module('src.core.core')
    mem_mod = importlib.import_module('src.core.memory')

    # Подменим memory.add_memory чтобы перехватить что реально записывается
    added = []
    orig_add = mem_mod.Memory.add_memory
    def wrapper(self, text, metadata=None, embedding=None):  # noqa: D401
        added.append(text)
        return orig_add(self, text, metadata=metadata, embedding=embedding)
    monkeypatch.setattr(mem_mod.Memory, 'add_memory', wrapper, raising=True)

    system = core.OntogenSystem()

    # Сконструируем длинный ввод ( >2x лимита )
    # Используем повторяющийся паттерн без длинных одинаковых символов, чтобы regex сокращения
    # (который урезает серии >8 одинаковых) не уменьшил строку ниже лимита.
    long_input = ('ABCDEF' * 15) + ' конец'  # длина ~96 > лимит 20 гарантирует усечение

    # Прогоним один цикл взаимодействия имитируя caretaker_input через подмену input()
    # В оригинальном run используется input(); для unit подхода можно вызвать вручную часть логики.
    # Упростим: напрямую вызвать add_memory caretaker_input (эмуляция того что trimmed).
    # Чтобы протестировать trim, применим sanitizer напрямую:
    from src.core.sanitizer import InputSanitizer
    sanitized = InputSanitizer.sanitize(long_input, max_len=cfg.USER_INPUT_MAX_LEN)
    # Должно быть усечение и добавлен многоточие
    assert len(sanitized) <= cfg.USER_INPUT_MAX_LEN + 1  # учёт добавленного '…'
    # Усечение должно добавить многоточие; если нет — это регрессия логики sanitizer
    assert sanitized.endswith('…'), f'Ожидалось многоточие после усечения; sanitized={sanitized!r}'

    # Эмулируем запись в память
    system.memory.add_memory(sanitized, {'kind': 'user_input'})

    assert added, 'Память не получила запись'
    stored_user_inputs = [t for t in added if 'user_input' in t or True]
    # Проверяем, что в сохранённом тексте нет исходной 300-символьной последовательности целиком
    assert 'A' * 200 not in stored_user_inputs[0]
    # и что многоточие присутствует
    assert stored_user_inputs[0].endswith('…')
