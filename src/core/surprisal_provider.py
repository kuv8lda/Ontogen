"""SurprisalProvider: унифицированное вычисление surprisal (mean negative log-prob).

Цели:
  - Централизовать логику, дублированную в разных backend (transformers, saiga/llama_cpp).
  - Нормализовать причины (reason) и источник (source) в едином формате.
  - Облегчить будущий вынос в порт (SurprisalPort) при переходе к hexagonal.

Contract (минимум):
  provider = SurprisalProvider()
  value, source, reason = provider.from_token_logprobs(token_logprobs, source_hint='transformers')
  value, source, reason = provider.from_transformer_scores(prompt_ids, full_ids, scores)

Причины (reason):
  - ok
  - empty (нет входного списка / токенов)
  - invalid_logprobs (все NaN/inf)
  - no_scores (scores пусты или нет сгенерированных токенов)
  - exception (любая непредвиденная ошибка)

Sources (source):
  - transformers
  - heuristic / llama_cpp / llama_cpp.eval_logits (пока внешний код может передать hint)
  - none (если не удалось вычислить)

Безопасность: никаких исключений наружу; всегда возвращает (value|None, source, reason).
"""
from __future__ import annotations

from typing import List, Optional, Iterable, Tuple, Any
import math

try:
    from .surprisal_utils import slice_generated_tokens
except Exception:  # pragma: no cover
    def slice_generated_tokens(prompt_ids, full_ids, max_tail=128):  # type: ignore
        try:
            if not prompt_ids or not full_ids:
                return [], 0
            p_len = len(prompt_ids)
            if len(full_ids) <= p_len:
                return [], p_len
            gen = list(full_ids[p_len:])
            if len(gen) > max_tail:
                gen = gen[-max_tail:]
            return gen, p_len
        except Exception:
            return [], 0


class SurprisalProvider:
    """Унифицированный провайдер surprisal.

    Реализует две стратегии:
      1. Прямо из списка log-probs (from_token_logprobs)
      2. Из сырых `scores` (logits) фреймворка transformers (from_transformer_scores)
    """

    def __init__(self, max_tail_tokens: int = 128):
        self.max_tail_tokens = max_tail_tokens

    # ---------------- public API ----------------
    def from_token_logprobs(self, logprobs: Iterable[float] | None, source_hint: str = 'transformers') -> Tuple[Optional[float], str, str]:
        try:
            if not logprobs:
                return None, 'none', 'empty'
            vals: List[float] = []
            for x in logprobs:
                try:
                    v = float(x)
                    if math.isnan(v) or math.isinf(v):
                        continue
                    vals.append(v)
                except Exception:
                    continue
            if not vals:
                return None, 'none', 'invalid_logprobs'
            surprisal = float(-sum(vals) / len(vals))
            return surprisal, source_hint, 'ok'
        except Exception:
            return None, 'none', 'exception'

    def from_transformer_scores(self, prompt_ids: List[int] | None, full_ids: List[int] | None, scores: Any) -> Tuple[Optional[float], str, str]:
        """Высчитывает surprisal из списка step logits (scores) transformers.

        scores: iterable шагов, где каждый шаг — тензор или массив [batch, vocab].
        """
        try:
            if not scores:
                return None, 'none', 'no_scores'
            gen_tokens, prompt_len = slice_generated_tokens(prompt_ids or [], full_ids or [], max_tail=self.max_tail_tokens)
            import torch.nn.functional as F  # noqa
            token_logprobs: List[float] = []
            for i, step_logits in enumerate(scores):
                try:
                    token_id = None
                    if i < len(gen_tokens):
                        token_id = int(gen_tokens[i])
                    else:
                        token_pos = prompt_len + i
                        if full_ids and token_pos < len(full_ids):
                            token_id = int(full_ids[token_pos])
                    if token_id is None:
                        continue
                    logp = F.log_softmax(step_logits, dim=-1)[0, token_id].item()
                    token_logprobs.append(float(logp))
                except Exception:
                    continue
            if not token_logprobs:
                return None, 'none', 'no_scores'
            val, src, reason = self.from_token_logprobs(token_logprobs, source_hint='transformers')
            return val, src, reason
        except Exception:
            return None, 'none', 'exception'


__all__ = ["SurprisalProvider"]
