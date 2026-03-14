import logging
logger = logging.getLogger('ontogen.brain')
try:  # structured LoggingPort (hexagonal) bootstrap (best-effort)
    from .logging_bootstrap import get_logger as _get_struct_logger  # type: ignore
    _struct_log = _get_struct_logger()
except Exception:  # pragma: no cover
    _struct_log = None  # type: ignore

# --- Optional heavy dependencies (transformers / torch) ---
try:  # transformers may be absent in minimal/test environments
    from transformers import GPT2Config, GPT2LMHeadModel, GPT2Tokenizer  # type: ignore
    _HAS_TRANSFORMERS = True
except Exception as _e:  # pragma: no cover - graceful degradation path
    logger.debug("transformers not available: %s", _e)
    GPT2Config = GPT2LMHeadModel = GPT2Tokenizer = None  # type: ignore
    _HAS_TRANSFORMERS = False

try:  # torch optional
    import torch  # type: ignore
    _HAS_TORCH = True
except Exception as _e:  # pragma: no cover
    logger.debug("torch not available: %s", _e)
    torch = None  # type: ignore
    _HAS_TORCH = False

import os
from config import DEBUG
from typing import Optional
import re
from .genparam_utils import adjust_generation_params
from .surprisal_utils import compute_surprisal_from_logprobs, slice_generated_tokens
try:
    from .surprisal_provider import SurprisalProvider  # единая точка surprisal
except Exception:  # pragma: no cover
    SurprisalProvider = None  # type: ignore

# --- Degraded stub if transformers missing ---
if not _HAS_TRANSFORMERS:
    class Brain:  # type: ignore
        """Degraded Brain: created when transformers isn't installed.
        Provides minimal API so higher layers/tests don't crash. Generation returns placeholder.
        """
        def __init__(self, *_, **__):
            logger.warning("Brain running in degraded mode (no transformers). Install 'transformers' and 'torch' for full capability.")
            self.generation_mode = 'safe'
            self.last_surprise = None
            self.last_surprise_source = 'none'
            self.last_surprise_reason = 'deps-missing'
            self.last_prefix_match_count = 0

        def set_generation_mode(self, mode):
            if mode in ('safe', 'creative'):
                self.generation_mode = mode
            else:
                logger.debug('Unknown generation mode (degraded): %s', mode)

        def get_generation_params(self, *_a, **_k):  # pragma: no cover - trivial
            return {}

        def think(self, observation, memory_context="", internal_state=None, step_id: Optional[str] = None):  # noqa: D401
            return "... (нужны зависимости модели для генерации)"

        def get_embedding(self, text):  # pragma: no cover - simple deterministic fallback
            # deterministic pseudo vector based on hash (length 8)
            h = abs(hash(text))
            return [(h >> (i * 8)) & 0xFF for i in range(8)]

    # Early exit: real implementation below is skipped
else:
    # --- Full implementation uses transformers/torch ---
    from typing import Optional  # re-import inside block to keep scope clear

    class Brain:
        def __init__(self, pretrained_path=None):
            self.generation_mode = 'safe'  # 'safe' (default) or 'creative'
            try:
                if _struct_log:
                    _struct_log.info('brain.init', pretrained=bool(pretrained_path))
                else:
                    logger.info('Brain init pretrained=%s', bool(pretrained_path))
            except Exception:
                pass
            
            # Инициализация токенизатора
            self.tokenizer = GPT2Tokenizer.from_pretrained('gpt2')
            self.tokenizer.pad_token = self.tokenizer.eos_token
            
            # ЛОГИКА ЗАГРУЗКИ: Если указан путь - грузим, если нет - создаём с нуля
            if pretrained_path:
                # Загружаем предобученную модель и токенизатор из указанной папки или репозитория
                try:
                    if _struct_log:
                        _struct_log.info('brain.load.pretrained', path=pretrained_path)
                    else:
                        logger.info('Loading pretrained model %s', pretrained_path)
                except Exception:
                    pass
                try:
                    # Если путь указывает на локальную директорию — используем local_files_only
                    if os.path.isdir(pretrained_path):
                        local_path = os.path.abspath(pretrained_path)
                        self.model = GPT2LMHeadModel.from_pretrained(local_path, local_files_only=True)
                        self.tokenizer = GPT2Tokenizer.from_pretrained(local_path, local_files_only=True)
                    else:
                        # Попытка загрузки как HF repo id (удобно для remote), но это может выбросить HFValidationError
                        self.model = GPT2LMHeadModel.from_pretrained(pretrained_path)
                        self.tokenizer = GPT2Tokenizer.from_pretrained(pretrained_path)

                    self.tokenizer.pad_token = self.tokenizer.eos_token
                except Exception as e:
                    # Явная и безопасная обработка ошибок загрузки
                    try:
                        if _struct_log:
                            _struct_log.warning('brain.load.failed', path=pretrained_path, error=str(e))
                        else:
                            logger.warning("Failed to load model from %s: %s", pretrained_path, e)
                    except Exception:
                        pass
                    # Попробуем с абсолютным путём и local_files_only на всякий случай
                    alt = os.path.abspath(pretrained_path)
                    if os.path.isdir(alt):
                        try:
                            if _struct_log:
                                _struct_log.info('brain.load.retry_local', alt_path=alt)
                            else:
                                logger.info('Retry local load at %s', alt)
                        except Exception:
                            pass
                        self.model = GPT2LMHeadModel.from_pretrained(alt, local_files_only=True)
                        self.tokenizer = GPT2Tokenizer.from_pretrained(alt, local_files_only=True)
                        self.tokenizer.pad_token = self.tokenizer.eos_token
                    else:
                        # Никакой дальнейшей попытки — пробрасываем исключение дальше
                        raise
            else:
                # Создание конфигурации и модели с нуля (старая логика)
                try:
                    if _struct_log:
                        _struct_log.info('brain.create.new', reason='no_pretrained')
                    else:
                        logger.info('Creating new model (random weights)')
                except Exception:
                    pass
                config = GPT2Config(
                    vocab_size=self.tokenizer.vocab_size,
                    n_embd=512,
                    n_layer=4,
                    n_head=4,
                    n_positions=512,
                    n_ctx=512
                )
                self.model = GPT2LMHeadModel(config)
            
            # Переводим модель в режим оценки (как и было)
            self.model.eval()
            try:
                if _struct_log:
                    _struct_log.info('brain.model.ready', pretrained=bool(pretrained_path))
                else:
                    logger.info('Model ready pretrained=%s', bool(pretrained_path))
            except Exception:
                pass
            # last observed surprisal (mean negative log-prob) from last generation
            self.last_surprise = None
            # source of surprisal ('transformers' or 'none')
            self.last_surprise_source = 'none'
            # reason string for surprisal calculation ('ok', 'no_scores', 'invalid_logprobs', etc.)
            self.last_surprise_reason = 'none'
            # placeholder for prefix match count diagnostics (kept for parity with other backends)
            self.last_prefix_match_count = 0
            
        def get_embedding(self, text):
            """Получает embedding текста (теперь используем отдельную модель из memory.py)"""
            if not _HAS_TORCH:
                # degrade to simple deterministic embedding
                h = abs(hash(text))
                return [(h >> (i * 8)) & 0xFF for i in range(16)]
            inputs = self.tokenizer(text, return_tensors='pt', truncation=True, max_length=512, padding=True)
            # ensure tensors are on the same device as the model (CPU/GPU)
            try:
                device = next(self.model.parameters()).device
                inputs = {k: v.to(device) for k, v in inputs.items()}
            except Exception:
                # leave inputs on CPU if device determination fails
                pass
            with torch.no_grad():
                outputs = self.model(**inputs, output_hidden_states=True)
                emb = outputs.hidden_states[-1].mean(dim=1).squeeze()
                try:
                    return emb.cpu().numpy()
                except Exception:
                    return emb.numpy()
        
        def set_generation_mode(self, mode):
            if mode in ('safe', 'creative'):
                self.generation_mode = mode
                logger.info(f'Generation mode set to {mode}')
            else:
                logger.warning(f'Unknown generation mode: {mode}')
        def get_generation_params(self, input_length, internal_state=None):
            """Return generation parameters based on mode and optional internal_state."""
            if self.generation_mode == 'creative':
                base = {
                    'max_new_tokens': 40,
                    'num_return_sequences': 1,
                    'temperature': 0.9,
                    'do_sample': True,
                    'pad_token_id': self.tokenizer.eos_token_id,
                    'top_k': 80,
                    'top_p': 0.98,
                    'repetition_penalty': 1.0,
                    'eos_token_id': self.tokenizer.eos_token_id,
                    'no_repeat_ngram_size': 2,
                }
            else:
                base = {
                    'max_new_tokens': 20,
                    'num_return_sequences': 1,
                    'temperature': 0.2,
                    'do_sample': True,
                    'pad_token_id': self.tokenizer.eos_token_id,
                    'top_k': 30,
                    'top_p': 0.92,
                    'repetition_penalty': 1.3,
                    'eos_token_id': self.tokenizer.eos_token_id,
                    'no_repeat_ngram_size': 4,
                }
            if internal_state:
                # placeholder future adjustments
                pass
            try:
                return adjust_generation_params(base, internal_state or {})
            except Exception:
                return base

        def think(self, observation, memory_context="", internal_state=None, step_id: Optional[str] = None):
            """Генерирует ответ на основе наблюдений и контекста памяти"""
            prompt = self._create_prompt(observation, memory_context, step_id=step_id)
            device = next(self.model.parameters()).device
            inputs = self.tokenizer(prompt, return_tensors='pt', truncation=True, max_length=400, padding=True)
            inputs = {k: v.to(device) for k, v in inputs.items()}
            input_length = inputs['input_ids'].shape[1]
            gen_params = self.get_generation_params(input_length, internal_state=internal_state)
            try:
                with torch.no_grad():
                    gen_kwargs = dict(gen_params)
                    gen_kwargs.setdefault('output_scores', True)
                    gen_kwargs.setdefault('return_dict_in_generate', True)
                    outputs = self.model.generate(
                        inputs['input_ids'],
                        attention_mask=inputs.get('attention_mask'),
                        **gen_kwargs
                    )
            except Exception:
                logger.exception('Error during model.generate()')
                return "Я размышляю..."
            try:
                full_response = self.tokenizer.decode(outputs.sequences[0], skip_special_tokens=True)
            except Exception:
                try:
                    full_response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
                except Exception:
                    full_response = str(outputs)
            try:
                self.last_surprise = None
                self.last_surprise_source = 'none'
                self.last_surprise_reason = 'none'
                if hasattr(outputs, 'scores') and outputs.scores:
                    scores = outputs.scores
                    seq = outputs.sequences[0]
                    _input_ids_val = inputs.get('input_ids')
                    if _input_ids_val is not None:
                        try:
                            prompt_ids = _input_ids_val[0].tolist()
                        except Exception:
                            try:
                                prompt_ids = list(_input_ids_val[0])
                            except Exception:
                                prompt_ids = []
                    else:
                        prompt_ids = []
                    full_ids = seq.tolist() if hasattr(seq, 'tolist') else list(seq)
                    gen_tokens, prompt_len = slice_generated_tokens(prompt_ids, full_ids, max_tail=128)
                    provider = getattr(self, '_surprisal_provider', None)
                    if provider is None and SurprisalProvider is not None:
                        try:
                            provider = self._surprisal_provider = SurprisalProvider()
                        except Exception:
                            provider = None
                    if provider is not None:
                        s_val, s_src, s_reason = provider.from_transformer_scores(prompt_ids, full_ids, scores)
                        self.last_surprise = s_val
                        self.last_surprise_source = s_src
                        self.last_surprise_reason = s_reason
                    else:
                        import torch.nn.functional as F
                        token_logprobs = []
                        for i, step_logits in enumerate(scores):
                            try:
                                token_id = None
                                if i < len(gen_tokens):
                                    token_id = int(gen_tokens[i])
                                else:
                                    token_pos = prompt_len + i
                                    if token_pos < len(full_ids):
                                        token_id = int(full_ids[token_pos])
                                if token_id is None:
                                    continue
                                logp = F.log_softmax(step_logits, dim=-1)[0, token_id].item()
                                token_logprobs.append(float(logp))
                            except Exception:
                                continue
                        if token_logprobs:
                            s = compute_surprisal_from_logprobs(token_logprobs)
                            if s is not None:
                                self.last_surprise = float(s)
                                self.last_surprise_source = 'transformers'
                                self.last_surprise_reason = 'ok'
                            else:
                                self.last_surprise = None
                                self.last_surprise_reason = 'invalid_logprobs'
                        else:
                            self.last_surprise = None
                            self.last_surprise_reason = 'no_scores'
            except Exception:
                self.last_surprise = None
                self.last_surprise_source = 'none'
                self.last_surprise_reason = 'exception'
            if DEBUG:
                try:
                    logger.debug("full_response raw (len=%d):\n%s\n--- END full_response ---", len(full_response), full_response)
                    logger.debug("prompt length tokens: %d", input_length)
                except Exception:
                    logger.exception('Failed to log full_response')
            response = self._clean_response(full_response, prompt)
            if DEBUG:
                logger.debug("cleaned response:\n%s\n--- END cleaned response ---", response)
            return response
        
        def _create_prompt(self, observation, memory_context, step_id: Optional[str] = None):
            """Создаёт структурированный промпт для модели.

            Поведение:
            - память обрезается до 600 символов для уменьшения размера контекста
            - если передан step_id, он помещается в короткий префикс (system-like) в начале промпта
            """
            def _truncate_mem(mem, max_chars=600):
                if not mem:
                    return ''
                mem = mem.strip()
                if len(mem) <= max_chars:
                    return mem
                sentences = re.split(r'(?<=[.!?\n])\s+', mem)
                out = ''
                for s in reversed(sentences):
                    if len(out) + len(s) + 1 > max_chars:
                        break
                    out = s + (' ' + out if out else '')
                return out.strip()
            prompt_parts = []
            if step_id:
                prompt_parts.append(f"[id:{step_id}]\n")
            mem_truncated = _truncate_mem(memory_context)
            if mem_truncated:
                prompt_parts.append(f"Прошлый опыт (сжат):\n{mem_truncated}\n")
            prompt_parts.append(f"Текущая ситуация:\n{observation}\n")
            prompt_parts.append("---\nИнструкции: Сгенерируй короткий, внятный и связный ответ. Не повторяй описание ситуации.\nОтвет:")
            final_prompt = "\n".join(prompt_parts)
            try:
                logger.debug("Prompt for model (len=%d chars):\n---\n%s\n---", len(final_prompt), final_prompt)
            except Exception:
                logger.exception('Failed to log prompt')
            return final_prompt
        
        def _clean_response(self, full_response, prompt):
            """Очищает ответ, удаляя промпт и обрезая до конца мысли."""
            if full_response.startswith(prompt):
                response = full_response[len(prompt):].strip()
            else:
                response = full_response.strip()
            m = re.finditer(r'[\.\?!](\s|$)', response)
            ends = [mo.end() for mo in m]
            cut = None
            if len(ends) >= 2:
                cut = ends[1]
            elif len(ends) == 1:
                cut = ends[0]
            if cut:
                response = response[:cut].strip()
            stop_phrases = ["Прошлый опыт:", "Текущая ситуация:", "Твои мысли и действия:", "Воспитатель говорит:"]
            for phrase in stop_phrases:
                if phrase in response:
                    response = response.split(phrase)[0]
            response = re.sub(r'(.)\1{4,}', r'\1\1\1', response)
            response = re.sub(r'[^а-яА-ЯёЁ\s]{6,}', ' ', response)
            response = re.sub(r'[\u0080-\u00ff]', '', response)
            response = ''.join(c for c in response if ord(c) >= 32 or c in ' \t\n\r')
            from improved_filters import ResponseFilter
            response = ResponseFilter.clean_response(response)
            return response.strip()
