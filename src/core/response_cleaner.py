"""Response Cleaner Service (implements ResponseCleanerPort)

Phase 1 extraction mirroring Brain._clean_response logic.
"""
from __future__ import annotations
from typing import List
import re
import logging

logger = logging.getLogger('ontogen.response_cleaner')

STOP_PHRASES = [
    "Прошлый опыт:",
    "Текущая ситуация:",
    "Твои мысли и действия:",
    "Воспитатель говорит:",
]

class ResponseCleaner:
    def __init__(self):
        pass

    def _trim_prompt_prefix(self, full_response: str, prompt: str) -> str:
        if full_response.startswith(prompt):
            return full_response[len(prompt):].strip()
        return full_response.strip()

    def _truncate_sentences(self, text: str) -> str:
        m = re.finditer(r'[\.!?](\s|$)', text)
        ends = [mo.end() for mo in m]
        cut = None
        if len(ends) >= 2:
            cut = ends[1]
        elif len(ends) == 1:
            cut = ends[0]
        if cut:
            return text[:cut].strip()
        return text.strip()

    def _remove_stop_phrases(self, text: str) -> str:
        for phrase in STOP_PHRASES:
            if phrase in text:
                text = text.split(phrase)[0]
        return text

    def _compress_repeats(self, text: str) -> str:
        text = re.sub(r'(.)\1{4,}', r'\1\1\1', text)
        return text

    def _strip_garbage(self, text: str) -> str:
        # Убираем только очевидные технические артефакты
        # НЕ удаляем обычные слова и символы!
        
        # Убираем только явные токены модели
        text = re.sub(r'<\|.*?\|>', '', text)  # специальные токены
        text = re.sub(r'\[INST\]|\[\/INST\]', '', text)  # инструкционные токены
        
        # Убираем очевидные кодировочные артефакты (но не обычную пунктуацию)
        text = re.sub(r'[\u0080-\u00ff]', '', text)  # расширенные ASCII символы
        
        # Убираем только непечатаемые символы (но оставляем пробелы, табы, переносы)
        text = ''.join(c for c in text if ord(c) >= 32 or c in ' \t\n\r')
        
        return text

    def _apply_filters(self, text: str) -> str:
        # Отключаем дополнительные фильтры для единственного разработчика
        # Онтоген должен иметь свободу выражения без излишней цензуры
        try:
            # Комментируем фильтры - они не нужны для частного использования
            # from improved_filters import ResponseFilter
            # text = ResponseFilter.clean_response(text)
            logger.debug('Content filtering disabled for single developer mode')
        except Exception:
            logger.debug('improved_filters unavailable or failed; skipping extra filters')
        return text

    def clean(self, full_response: str, prompt: str) -> str:
        try:
            text = self._trim_prompt_prefix(full_response, prompt)
            text = self._truncate_sentences(text)
            text = self._remove_stop_phrases(text)
            text = self._compress_repeats(text)
            text = self._strip_garbage(text)
            text = self._apply_filters(text)
            return text.strip()
        except Exception:
            logger.exception('Response cleaning failed; returning raw tail')
            return full_response[-512:].strip()

__all__ = ["ResponseCleaner"]
