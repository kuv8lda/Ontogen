"""Interest / World Curiosity module.

Stage 1 implementation: monitors novelty, intrinsic reward and lexical diversity
to detect boredom and trigger self-generated exploratory questions.

Design goals:
 - Lightweight: no heavy NLP dependencies beyond regex tokenization.
 - Deterministic & stable: conservative thresholds, gradual boredom counter.
 - Extensible: can later plug semantic clustering / embedding coverage.

Metrics:
 - coverage_ratio = unique_tokens / total_tokens (sliding window)
 - boredom_counter increments when (novelty < novelty_thr AND intrinsic_reward < reward_thr AND coverage_ratio < coverage_low_thr)
 - When boredom_counter >= boredom_limit -> produce a curiosity question.

Returned dict from update():
    {
      'boredom_level': int,
      'coverage': float,
      'question': Optional[str]
    }
"""
from __future__ import annotations
from typing import Deque, Dict, Optional
from collections import deque
import re
import random

_TOKEN_RE = re.compile(r"[A-Za-zА-Яа-яЁё0-9_]+")


class InterestManager:
    def __init__(self,
                 token_window: int = 200,
                 novelty_thr: float = 0.15,
                 reward_thr: float = 0.01,
                 coverage_low_thr: float = 0.35,
                 boredom_limit: int = 6,
                 min_steps_between_questions: int = 5):
        self.token_window = max(50, token_window)
        self.tokens: Deque[str] = deque(maxlen=self.token_window)
        self.novelty_thr = novelty_thr
        self.reward_thr = reward_thr
        self.coverage_low_thr = coverage_low_thr
        self.boredom_limit = boredom_limit
        self.min_steps_between_questions = min_steps_between_questions
        self.boredom_counter = 0
        self.step = 0
        self.last_question_step = -1000
        self._question_templates = [
            "Что нового происходит вокруг?",
            "Можешь подробнее описать окружающий мир?",
            "Расскажи о вещах, которых я ещё не знаю.",
            "Есть ли изменения в среде недавно?",
            "Какие события происходят вне текущего контекста?",
            "Что я мог упустить в окружающей обстановке?",
            "Опиши детали мира, которые редко упоминались."
        ]

    def _tokenize(self, text: str):
        if not text:
            return []
        toks = [t.lower() for t in _TOKEN_RE.findall(text) if len(t) > 2]
        return toks

    def update(self, novelty: float, intrinsic_reward: float, text: str) -> Dict[str, Optional[float]]:
        self.step += 1
        toks = self._tokenize(text)
        for t in toks:
            self.tokens.append(t)
        total = len(self.tokens)
        unique = len(set(self.tokens)) if total else 0
        coverage_ratio = (unique / total) if total else 0.0

        # boredom condition: low novelty, low reward, low coverage diversity
        if (novelty < self.novelty_thr and intrinsic_reward < self.reward_thr and coverage_ratio < self.coverage_low_thr):
            self.boredom_counter += 1
        else:
            # gentle decay
            self.boredom_counter = max(0, self.boredom_counter - 1)

        question: Optional[str] = None
        if self.boredom_counter >= self.boredom_limit and (self.step - self.last_question_step) >= self.min_steps_between_questions:
            question = random.choice(self._question_templates)
            self.last_question_step = self.step
            # reduce counter to avoid immediate retrigger
            self.boredom_counter = int(self.boredom_counter * 0.5)

        return {
            'boredom_level': float(self.boredom_counter),
            'coverage': float(coverage_ratio),
            'question': question
        }

__all__ = ["InterestManager"]
