"""Prompt Builder Service (implements PromptBuilderPort)

Phase 1 extraction of logic previously in Brain._create_prompt.
Behavior must remain byte-for-byte equivalent where possible.
"""
from __future__ import annotations
from typing import Optional
import re
import logging

logger = logging.getLogger('ontogen.prompt')

class PromptBuilder:
    """Concrete implementation of PromptBuilderPort.

    build() reproduces prior formatting:
    [id:<step_id>] (optional)\n
    Прошлый опыт (сжат):\n<memory>\n
    Текущая ситуация:\n<observation>\n
    ---\nИнструкции: ...\nОтвет:
    """

    def __init__(self, max_memory_chars: int = 600):
        self.max_memory_chars = max_memory_chars

    def _truncate_mem(self, mem: str) -> str:
        if not mem:
            return ''
        mem = mem.strip()
        if len(mem) <= self.max_memory_chars:
            return mem
        # attempt sentence-based tail keep (as in previous implementation)
        sentences = re.split(r'(?<=[.!?\n])\s+', mem)
        out = ''
        for s in reversed(sentences):
            if len(out) + len(s) + 1 > self.max_memory_chars:
                break
            out = s + (' ' + out if out else '')
        return out.strip()

    def build(self, observation: str, memory_context: str, *, step_id: Optional[str] = None) -> str:
        parts: list[str] = []
        if step_id:
            parts.append(f"[id:{step_id}]\n")
        mem_truncated = self._truncate_mem(memory_context)
        if mem_truncated:
            parts.append(f"Прошлый опыт (сжат):\n{mem_truncated}\n")
        parts.append(f"Текущая ситуация:\n{observation}\n")
        parts.append("---\nИнструкции: Сгенерируй короткий, внятный и связный ответ. Не повторяй описание ситуации.\nОтвет:")
        final = "\n".join(parts)
        try:
            logger.debug("Prompt built (len=%d)", len(final))
        except Exception:
            pass
        return final

__all__ = ["PromptBuilder"]
