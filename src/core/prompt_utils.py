"""Утилиты для формирования prompt'ов: дедуп, резюмирование и ограничение длины памяти."""
import re


def truncate_and_dedupe_memories(mem_texts, max_chars=600, keep_sentences=3):
    """Принимает список текстов (в порядке релевантности), возвращает сжатую строку.

    - убирает точные дубли по начальным 120 символам
    - оставляет не более keep_sentences элементов
    - обрезает каждую запись до max_chars в сумме через простую логику
    """
    if not mem_texts:
        return ''
    seen = set()
    parts = []
    for t in mem_texts:
        if not t:
            continue
        s = t.strip()
        key = s[:120]
        if key in seen:
            continue
        seen.add(key)
        parts.append(s)
        if len(parts) >= keep_sentences:
            break

    if not parts:
        return ''

    # Try to keep most informative tail up to max_chars
    out = ''
    for p in parts:
        if len(out) + len(p) + 1 <= max_chars:
            out += (p + '\n')
        else:
            # append truncated version (keep last sentences of p)
            sentences = re.split(r'(?<=[.!?\n])\s+', p)
            tail = ''
            for s in reversed(sentences):
                if len(tail) + len(s) + 1 > max_chars - len(out):
                    break
                tail = s + (' ' + tail if tail else '')
            if tail:
                out += tail + '\n'
            break

    return out.strip()
