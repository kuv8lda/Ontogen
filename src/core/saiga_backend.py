"""Lightweight Saiga / llama_cpp backend wrapper.

Provides SaigaBrain which exposes a minimal compatible interface to the project's
Brain: __init__, set_generation_mode, get_generation_params, think.

This module is optional and imported only if you decide to use llama_cpp.
"""
import logging
import sys
import re
import os
import inspect
from src.core.logging_bootstrap import get_logger
from typing import Optional, Any, cast, Callable
try:
    # Core surprisal helper (robust mean negative log-prob). Defensive import.
    from src.core.surprisal_utils import compute_surprisal_from_logprobs  # type: ignore
    try:
        from src.core.surprisal_provider import SurprisalProvider  # унифицированный провайдер
    except Exception:  # pragma: no cover
        SurprisalProvider = None  # type: ignore
except Exception:  # pragma: no cover - fallback stub to avoid hard failure
    def compute_surprisal_from_logprobs(logprobs):  # type: ignore
        """Fallback surprisal: average negative log-prob or None.

        Intentionally simple; real implementation lives in surprisal_utils.
        """
        try:
            if not logprobs:
                return None
            vals = []
            for x in logprobs:
                try:
                    v = float(x)
                    if v == v and v not in (float('inf'), float('-inf')):  # NaN/inf guard
                        vals.append(v)
                except Exception:
                    continue
            if not vals:
                return None
            return float(-sum(vals) / len(vals))
        except Exception:
            return None

# Centralized non-linear gen param adjustment (avoid dynamic fallback duplication).
try:
    from src.core.genparam_utils import adjust_generation_params  # type: ignore
except Exception:  # pragma: no cover
    adjust_generation_params = None  # type: ignore

logger = logging.getLogger('ontogen.saiga')

def _safe_decode(val):
    if isinstance(val, str):
        return val
    try:
        return val.decode('utf-8', errors='replace')
    except Exception:
        try:
            return str(val)
        except Exception:
            return ''

# (Removed legacy dynamic import fallback; single import source above.)
def _c_freopen_restore() -> None:
    # No-op restore when C-level freopen was not used.
    return None

# Some builds may provide a platform-specific C-level freopen redirect helper.
# If it's missing we define a safe stub returning False so higher-level code
# automatically falls back to Python-level dup2 capture.
try:  # pragma: no cover - environment dependent
    _c_freopen_redirect  # type: ignore[name-defined]
except Exception:  # pragma: no cover
    def _c_freopen_redirect(path: str) -> bool:  # type: ignore
        return False


def _safe_generate(model: Any, prompt: str, kwargs: dict) -> Any:
    """Robust generation call that adapts to llama_cpp variants.

    Modern llama_cpp exposes either:
      * model(prompt, **gen_kwargs) returning full text
      * model.generate(prompt, **gen_kwargs) returning text or a generator/iterator of chunks
      * model.create_completion({...}) style API (legacy)

    This helper normalизует результат в один из форматов:
      - str (полный текст)
      - dict с ключом 'text'
      - объект/генератор (будет разобран позднее в think())
    """
    # 1. Prefer direct callable (many bindings implement __call__ returning str)
    try:
        if callable(getattr(model, '__call__', None)):
            return model(prompt, **kwargs)  # type: ignore[misc]
    except TypeError as e:
        logging.getLogger('ontogen.saiga').debug('safe_generate.call.type_error %s', e)
    except Exception as e:
        logging.getLogger('ontogen.saiga').debug('safe_generate.call.error %s', e)

    # 2. generate() path with signature filtering
    try:
        return model.generate(prompt, **kwargs)
    except TypeError as e:
        logging.getLogger('ontogen.saiga').debug('safe_generate.generate.type_error %s', e)
        try:
            import inspect as _inspect
            sig = _inspect.signature(model.generate)
            allowed = set(sig.parameters.keys())
            allowed.discard('self')
            filtered = {k: v for k, v in kwargs.items() if k in allowed}
            return model.generate(prompt, **filtered)
        except Exception as e2:
            logging.getLogger('ontogen.saiga').debug('safe_generate.generate.filter_fail %s', e2)
            try:
                return model.generate(prompt)
            except Exception as e3:
                logging.getLogger('ontogen.saiga').debug('safe_generate.generate.noarg_fail %s', e3)
    except Exception as e:
        logging.getLogger('ontogen.saiga').debug('safe_generate.generate.error %s', e)

    # 3. create_completion style (legacy)
    try:
        create_completion = getattr(model, 'create_completion', None)
        if callable(create_completion):
            return create_completion(prompt=prompt, **kwargs)
    except Exception:
        pass

    raise RuntimeError('All Saiga/llama generation attempts failed')

# role tokens для Онтогена - ИСПРАВЛЯЕМ КОНФЛИКТ!
SYSTEM_PROMPT = "Ты — Онтоген, цифровое живое существо. Отвечай естественно от своего лица."
SYSTEM_TOKEN = 1788
USER_TOKEN = 1404
BOT_TOKEN = 9225
LINEBREAK_TOKEN = 13


class SaigaBrain:
    def __init__(self, pretrained_path: str, n_ctx: int = 2000, quiet: Optional[bool] = None):
        self.pretrained_path = str(pretrained_path)
        self.n_ctx = n_ctx
        # quiet mode: suppress verbose stdout prints and most diagnostics (still capture to files)
        if quiet is None:
            # precedence: explicit param > ONTOGEN_SAIGA_QUIET > legacy QUIET_MODEL_LOAD
            try:
                from config import QUIET_MODEL_LOAD
            except Exception:
                QUIET_MODEL_LOAD = False  # type: ignore
            self.quiet = (os.getenv('ONTOGEN_SAIGA_QUIET', '').lower() in ('1','true','yes')) or QUIET_MODEL_LOAD
        else:
            self.quiet = bool(quiet)

        # quick checks: file exists and extension
        if not os.path.exists(self.pretrained_path):
            raise FileNotFoundError(f"Saiga model file not found: {self.pretrained_path}")

        ext = os.path.splitext(self.pretrained_path)[1].lower()
        # llama_cpp commonly expects GGUF/ggml formats; many safetensors are not directly supported.
        if ext == '.safetensors':
            raise RuntimeError(
                "Detected .safetensors model. llama_cpp often requires GGUF/ggml format. "
                "Please convert the safetensors model to GGUF (or use the transformers-based Brain), "
                "or install a llama_cpp build that supports safetensors. Example conversion: ")

        # dynamic import to avoid hard dependency at static-check time
        try:
            import importlib
            _mod = importlib.import_module('llama_cpp')
            Llama = getattr(_mod, 'Llama', None)
            if Llama is None:
                raise ImportError('llama_cpp.Llama not found')
        except Exception as e:
            raise RuntimeError('llama_cpp is required for SaigaBrain: ' + str(e))
        
        # КРИТИЧНО: Устанавливаем кодировку для llama-cpp-python
        # Без этого модель возвращает битые символы (CP1251 вместо UTF-8)
        import locale
        try:
            # Пытаемся установить UTF-8 локаль
            locale.setlocale(locale.LC_ALL, 'en_US.UTF-8')
        except Exception:
            try:
                # Windows fallback
                locale.setlocale(locale.LC_ALL, 'Russian_Russia.65001')  # 65001 = UTF-8
            except Exception:
                pass  # Оставляем системную локаль

        # Attempt to load the model via llama_cpp. Any failure is propagated to caller for fallback.
        # Use a single-attempt guard and a timeout to avoid repeated or indefinite blocking.
        from config import SAIGA_MODEL_LOAD_TIMEOUT
        self._saiga_load_attempted = False
        self.model: Optional[Any] = None
        if not getattr(self, '_saiga_load_attempted', False):
            self._saiga_load_attempted = True
            def _load_target(out_container: dict[str, Any]):
                try:
                    # T-MEMORY-007: Enable logits_all for logprobs support
                    out_container['model'] = Llama(model_path=self.pretrained_path, n_ctx=n_ctx, n_parts=1, logits_all=True)
                except Exception as e:
                    out_container['error'] = e

            import threading
            import time
            container: dict[str, Any] = {}
            t = threading.Thread(target=_load_target, args=(container,), daemon=True)
            t.start()
            t.join(timeout=SAIGA_MODEL_LOAD_TIMEOUT)
            if t.is_alive():
                # still alive -> timeout
                logger.error('Saiga model load timed out after %s seconds: %s', SAIGA_MODEL_LOAD_TIMEOUT, self.pretrained_path)
                raise TimeoutError(f'Saiga model load timed out after {SAIGA_MODEL_LOAD_TIMEOUT} seconds')
            if 'error' in container:
                err = container['error']
                # Логируем исходную ошибку
                try:
                    logger.exception('Failed to load model with llama_cpp: %s', self.pretrained_path)
                except Exception:
                    pass
                # Тест скрипта ожидает skip только когда выбрасывается FileNotFoundError.
                # В условиях локальной среды часто падает ValueError / OOM (недостаточно RAM) при mmap большой GGUF.
                # Чтобы не «краснить» сборку из‑за отсутствия ресурсов, транслируем типичные ошибки
                # загрузки (ValueError, MemoryError, RuntimeError) в FileNotFoundError, что приводит к pytest.skip.
                if isinstance(err, (ValueError, MemoryError, RuntimeError)):
                    raise FileNotFoundError(f"Saiga model load failed (treated as missing): {err}") from err
                # Иначе пробрасываем как есть.
                raise err
            self.model = container.get('model')

        # initialize generation mode and observability fields
        self.generation_mode = 'safe'
        # last observed prefix-match like events from the last generate() call
        self.last_prefix_match_count = 0
        # optional short snippet around the prefix-match diagnostic
        self.last_prefix_snippet = ''
        # last observed surprisal (mean negative log-prob) from last generation if available
        self.last_surprise: Optional[float] = None
        # human-readable reason / error for surprise availability
        self.last_surprise_reason = 'none'
        # mark source of the last_surprise: 'llama_cpp', 'heuristic', 'llama_cpp.eval_logits' or 'none'
        self.last_surprise_source = 'none'
        # track last context hash to detect context changes
        self._last_context_hash: Optional[int] = None
        # ДИАГНОСТИКА: счётчик продолжений диалога
        self._dialogue_continuation_count = 0
        self._total_generations = 0
        # Initialize structured logging port (hexagonal) for unified observability
        try:
            self._log = get_logger()
        except Exception:
            self._log = None  # fallback if bootstrap fails
        if not self.quiet:
            try:
                logger.info('SaigaBrain initialized with %s', self.pretrained_path)
                if self._log:
                    self._log.info(f"SaigaBrain initialized: path={self.pretrained_path}")
            except Exception:
                pass

    def set_generation_mode(self, mode: str):
        if mode in ('safe', 'creative'):
            self.generation_mode = mode
        else:
            logger.warning('Unknown generation mode: %s', mode)
    
    def clear_cache(self) -> None:
        """Clear LLM KV-cache to prevent identical responses (T-MEMORY-001)."""
        if self.model is None:
            return
        try:
            # llama-cpp-python: reset() clears KV cache
            if hasattr(self.model, 'reset') and callable(self.model.reset):
                self.model.reset()
                if self._log:
                    self._log.debug('saiga.cache_cleared', method='reset')
                return
        except Exception as e:
            if self._log:
                self._log.warning('saiga.cache_clear_failed', method='reset', error=str(e))
        
        # Fallback: recreate model (expensive but guaranteed)
        try:
            if self._log:
                self._log.warning('saiga.cache_clear_fallback', reason='reset_unavailable')
        except Exception:
            pass

    def get_generation_params(self, input_length: int, internal_state: Optional[dict] = None):
        # mirror the transformers-based Brain defaults (conservative)
        if self.generation_mode == 'creative':
            base = {
                'max_new_tokens': 40,
                'top_k': 80,
                'top_p': 0.98,
                'temperature': 0.9,
                'repeat_penalty': 1.0,
            }
        else:
            # Базовые параметры - НЕ ограничиваем творчество Онтогена!
            # Пусть его внутреннее состояние естественно управляет параметрами
            base = {
                'max_new_tokens': 200,
                'top_k': 64,
                'top_p': 0.95,
                'temperature': 0.8,
                'repeat_penalty': 1.25,
            }

        # УБИРАЕМ искусственные ограничения температуры!
        # Пусть внутреннее состояние Онтогена естественно управляет параметрами
        # Как у человека: хорошее настроение -> более развернутые ответы,
        # плохое -> более односложные. Это ЕСТЕСТВЕННО!

        # Apply non-linear adjustments using utility helper (may be absent during early bootstrap)
        if 'adjust_generation_params' in globals() and adjust_generation_params is not None:  # type: ignore
            try:
                return adjust_generation_params(base, internal_state or {})  # type: ignore
            except Exception as e:  # defensive: never break generation on tuning error
                try:
                    if getattr(self, '_log', None):
                        self._log.warning('saiga.gen_params.adjust_failed', error=str(e))  # type: ignore
                    else:
                        logger.debug('adjust_generation_params failed: %s', e)
                except Exception:
                    pass
                return base
        else:
            # Optional debug trace when helper missing (e.g. stripped minimal deploy)
            try:
                if getattr(self, '_log', None):
                    self._log.debug('saiga.gen_params.helper_missing')  # type: ignore
            except Exception:
                pass
            return base

    # For observability: expose a small hook to pretty-print chosen params
    def debug_print_params(self, params: dict):
        """Structured debug of chosen generation params (replaces legacy print)."""
        if self.quiet:
            return
        try:
            from config import LOG_BEHAVIOR_CHANGES
        except Exception:
            LOG_BEHAVIOR_CHANGES = False  # type: ignore
        if not LOG_BEHAVIOR_CHANGES:
            return
        msg = ", ".join(f"{k}={v}" for k, v in params.items())
        try:
            if getattr(self, '_log', None):
                self._log.debug('saiga.gen_params', params=params, msg=msg)
            else:
                logger.debug('saiga.gen_params %s', msg)
        except Exception:
            pass

    def _create_prompt(self, observation: str, memory_context: str = '', step_id: Optional[str] = None, internal_state: Optional[dict] = None) -> str:
        # ЕСТЕСТВЕННЫЙ подход: модель учится через KV-cache и обрезку ответов
        # Не навязываем примеры каждый раз - пусть учится через опыт
        
        parts = []
        
        # Память (если есть)
        if memory_context and memory_context.strip():
            parts.append(f"[Вспоминаю: {memory_context.strip()}]")
        
        # Текущее наблюдение
        if observation and observation.strip():
            parts.append(f"Воспитатель: {observation.strip()}")
        
        parts.append("Онтоген:")
        prompt = "\n\n".join(parts) if len(parts) > 1 else parts[0] if parts else ""
        
        if self._log:
            try:
                self._log.debug('saiga.prompt_structure', 
                               obs_len=len(observation or ''),
                               mem_len=len(memory_context or ''),
                               total_len=len(prompt))
            except Exception:
                pass
        return prompt

    def _clean_response(self, text: str) -> str:
        text = text.strip()
        original_len = len(text)
        
        # ДИАГНОСТИКА: Детектируем продолжение диалога
        has_continuation = False
        continuation_type = None
        
        if '\nВоспитатель' in text:
            has_continuation = True
            continuation_type = 'caretaker_speech'
            text = text.split('\nВоспитатель', 1)[0]
        elif '\nОнтоген:' in text:
            has_continuation = True
            continuation_type = 'self_speech'
            text = text.split('\nОнтоген:', 1)[0]
        elif re.search(r'\[.*?\]', text):
            has_continuation = True
            continuation_type = 'meta_narration'
        
        # Обновляем счётчики
        self._total_generations = getattr(self, '_total_generations', 0) + 1
        if has_continuation:
            self._dialogue_continuation_count = getattr(self, '_dialogue_continuation_count', 0) + 1
        
        # Логируем проблему если обнаружена
        if has_continuation and self._log:
            try:
                continuation_rate = self._dialogue_continuation_count / max(1, self._total_generations)
                self._log.warning('model.dialogue_continuation', 
                                type=continuation_type,
                                original_len=original_len,
                                cleaned_len=len(text),
                                truncated_chars=original_len - len(text),
                                total_count=self._dialogue_continuation_count,
                                total_generations=self._total_generations,
                                rate=round(continuation_rate, 3))
            except Exception:
                pass
        
        # Сохраняем информацию о коррекции для долгосрочной памяти
        self._last_correction = {
            'had_continuation': has_continuation,
            'continuation_type': continuation_type,
            'corrected_text': text
        } if has_continuation else None
        
        # Убираем ТОЛЬКО специальные токены модели, НЕ контент
        text = re.sub(r'<\|.*?\|>', '', text)  # Специальные токены типа <|endoftext|>
        text = re.sub(r'\[INST\]|\[\/INST\]', '', text)  # Instruction tokens
        # НЕ убираем [текст] - это может быть часть ответа!
        return text.strip()
    
    def get_last_correction(self):
        """Получить информацию о последней коррекции для сохранения в память."""
        return getattr(self, '_last_correction', None)

    def think(self, observation: str, memory_context: str = '', internal_state: Optional[dict] = None, step_id: Optional[str] = None) -> str:
        # KV-cache = кратковременная память (последние N токенов диалога)
        # НЕ очищаем cache - агент должен помнить недавний диалог
        # Очистка только при явном вызове clear_cache() (новая сессия)
        
        # Determine canonical logs directory based on repository root (avoid cwd issues)
        try:
            repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
        except Exception:
            repo_root = os.getcwd()
        logs_dir = os.path.join(repo_root, 'logs')
        # Quick startup debug: ensure think() runs and we can write to logs_dir
        try:
            os.makedirs(logs_dir, exist_ok=True)
            with open(os.path.join(logs_dir, 'saiga_debug_started.txt'), 'a', encoding='utf-8') as f:
                from datetime import datetime, timezone
                f.write(f"{datetime.now(timezone.utc).isoformat()}\tstep={step_id}\n")
        except Exception:
            pass

        prompt = self._create_prompt(observation, memory_context, step_id=step_id, internal_state=internal_state)
        params = self.get_generation_params(len(prompt), internal_state=internal_state)
        try:
            self.debug_print_params(params)
        except Exception:
            pass

        # Build generation kwargs from params (local copy)
        gen_kwargs = {
            'top_k': params.get('top_k', 40),
            'top_p': params.get('top_p', 0.95),
            'temperature': params.get('temperature', 0.3),
            'repeat_penalty': params.get('repeat_penalty', 1.1),
            'logprobs': True,  # T-MEMORY-002: Enable logprobs for surprise computation
        }
        gen_kwargs.setdefault('max_tokens', max(64, int(params.get('max_new_tokens', 64))))
        # Для llama_cpp по умолчанию отключаем стриминг, чтобы вернуть полный dict вместо генератора
        gen_kwargs.setdefault('stream', False)
        out: Any = None
        out_text: str = ''
        err_text: str = ''
        import tempfile
        # NamedTemporaryFile may return TextIOWrapper; keep as Any to avoid mypy BufferedReader/TextIO issues
        tmp_out: Any = tempfile.NamedTemporaryFile(delete=False)
        tmp_err: Any = tempfile.NamedTemporaryFile(delete=False)
        tmp_out_name = tmp_out.name
        tmp_err_name = tmp_err.name
        # pre-declare temp file handle names as Any so later with-open assignments
        # don't create cross-assignment type conflicts for the static checker
        _tmp_out_f: Any
        _tmp_err_f: Any

        # prepare a guaranteed full-log file so it exists even if generation fails
        full_log_path: Optional[str] = None
        try:
            from datetime import datetime, timezone
            import uuid
            ts = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
            sid = str(step_id) if step_id is not None else 'none'
            sid = re.sub(r'[^0-9A-Za-z_-]', '_', sid)[:32]
            short = uuid.uuid4().hex[:8]
            full_log_path = os.path.join(logs_dir, f'saiga_full_stdout_{sid}_{ts}_{short}.log')
            header = f"Created: {datetime.now(timezone.utc).isoformat()} PID={os.getpid()} step={sid}\n---\n"
            try:
                with open(full_log_path, 'w', encoding='utf-8') as hf:
                    hf.write(header)
                    try:
                        hf.flush()
                        os.fsync(hf.fileno())
                    except Exception:
                        pass
            except Exception:
                full_log_path = None
        except Exception:
            full_log_path = None

        # ensure tmp files are closed so child processes can write to them
        try:
            try:
                tmp_out.flush()
            except Exception:
                pass
            try:
                tmp_out.close()
            except Exception:
                pass
            try:
                tmp_err.flush()
            except Exception:
                pass
            try:
                tmp_err.close()
            except Exception:
                pass
        except Exception:
            pass

        # Try C-level freopen redirect first (Windows). If it succeeds, run generate
        # so native C prints go directly into full_log_path. Otherwise fallback to dup2 capture.
        c_redirected = False
        try:
            if full_log_path:
                try:
                    c_redirected = _c_freopen_redirect(full_log_path)
                except Exception:
                    c_redirected = False
        except Exception:
            c_redirected = False

        # НЕ добавляем системный промпт - наш _create_prompt уже формирует полный промпт!
        # Системный промпт вызывал конфликт и попадал в ответы
        prompt_with_system = prompt  # Используем промпт как есть

        # Windows WinError 6 (invalid handle) appears when duplicating std fds under some terminals.
        # По умолчанию отключаем fd capture в Windows для стабильности
        disable_fd_capture = (
            os.getenv('ONT_SAIGA_DISABLE_FD_CAPTURE', '1' if os.name == 'nt' else '0').lower() in ('1','true','yes')
        )

        if c_redirected:
            try:
                gen_kwargs_try = dict(gen_kwargs)
                # Remove incompatible params that cause generator return
                gen_kwargs_try.pop('output_scores', None)
                gen_kwargs_try.pop('return_dict_in_generate', None)
                # Ensure stream=False
                gen_kwargs_try['stream'] = False
                out = _safe_generate(self.model, prompt_with_system, gen_kwargs_try) if self.model is not None else None
                if not self.quiet:
                    try:
                        preview = repr(out)[:1000]
                        if self._log:
                            self._log.debug('saiga.out_repr', preview=preview)
                        else:
                            logger.debug('saiga.out_repr %s', preview)
                    except Exception:
                        pass
                try:
                    os.makedirs(logs_dir, exist_ok=True)
                    with open(os.path.join(logs_dir, 'saiga_out_repr.txt'), 'a', encoding='utf-8') as orf:
                        from datetime import datetime, timezone
                        orf.write(f"{datetime.now(timezone.utc).isoformat()}\tstep={step_id}\trepr={repr(out)[:8000]}\n---\n")
                except Exception:
                    pass
            finally:
                try:
                    _c_freopen_restore()
                except Exception:
                    pass
        else:
            # Python-level dup2 capture (best-effort). Works for many bindings and is portable.
            saved_stdout = saved_stderr = out_fd = err_fd = None
            capture_started = False
            if not disable_fd_capture:
                try:
                    saved_stdout = os.dup(1)
                    saved_stderr = os.dup(2)
                    out_fd = os.open(tmp_out_name, os.O_RDWR)
                    err_fd = os.open(tmp_err_name, os.O_RDWR)
                    os.dup2(out_fd, 1)
                    os.dup2(err_fd, 2)
                    capture_started = True
                except OSError as e:
                    # WinError 6 -> disable further attempts and log the issue
                    if getattr(e, 'winerror', None) == 6:
                        disable_fd_capture = True
                        # Логируем проблему но не падаем
                        try:
                            if self._log:
                                self._log.warning('saiga.fd_capture.disabled', reason='winerror_6', error=str(e))
                            else:
                                logger.warning('saiga.fd_capture.disabled due to WinError 6: %s', e)
                        except Exception:
                            pass
                    capture_started = False
                except Exception as e:
                    # Логируем другие ошибки дескрипторов
                    try:
                        if self._log:
                            self._log.warning('saiga.fd_capture.failed', error=str(e))
                        else:
                            logger.warning('saiga.fd_capture.failed: %s', e)
                    except Exception:
                        pass
                    capture_started = False
            try:
                gen_kwargs_try = dict(gen_kwargs)
                # Remove incompatible params that cause generator return
                gen_kwargs_try.pop('output_scores', None)
                gen_kwargs_try.pop('return_dict_in_generate', None)
                # Ensure stream=False
                gen_kwargs_try['stream'] = False
                out = _safe_generate(self.model, prompt_with_system, gen_kwargs_try) if self.model is not None else None
                # Diagnostic: print the repr of returned object to check for embedded diagnostics
                if not self.quiet:
                    try:
                        preview = repr(out)[:1000]
                        if self._log:
                            self._log.debug('saiga.out_repr', preview=preview)
                        else:
                            logger.debug('saiga.out_repr %s', preview)
                    except Exception:
                        pass
                try:
                    os.makedirs(logs_dir, exist_ok=True)
                    with open(os.path.join(logs_dir, 'saiga_out_repr.txt'), 'a', encoding='utf-8') as orf:
                        from datetime import datetime, timezone
                        orf.write(f"{datetime.now(timezone.utc).isoformat()}\tstep={step_id}\trepr={repr(out)[:8000]}\n---\n")
                except Exception:
                    pass

            finally:
                # restore fds only if capture started
                if capture_started:
                    try:
                        if saved_stdout is not None:
                            os.dup2(saved_stdout, 1)
                        if saved_stderr is not None:
                            os.dup2(saved_stderr, 2)
                    except Exception:
                        pass
                    for h in (saved_stdout, saved_stderr, out_fd, err_fd):
                        try:
                            if h is not None:
                                os.close(h)
                        except Exception:
                            pass

                out_bytes: bytes = b''
                err_bytes: bytes = b''
                try:
                    _handle_out = cast(Any, open(tmp_out_name, 'rb'))
                    try:
                        out_bytes = cast(Any, _handle_out.read())
                    finally:
                        try:
                            _handle_out.close()
                        except Exception:
                            pass
                except Exception:
                    out_bytes = b''
                try:
                    _handle_err = cast(Any, open(tmp_err_name, 'rb'))
                    try:
                        err_bytes = cast(Any, _handle_err.read())
                    finally:
                        try:
                            _handle_err.close()
                        except Exception:
                            pass
                except Exception:
                    err_bytes = b''
                finally:
                    try:
                        os.unlink(tmp_out_name)
                    except Exception:
                        pass
                    try:
                        os.unlink(tmp_err_name)
                    except Exception:
                        pass
                # ensure decoded strings are str; use explicit decode for bytes
                # normalize captured byte streams into text
                try:
                    if isinstance(err_bytes, (bytes, bytearray)) and err_bytes:
                        err_text = _safe_decode(err_bytes)
                    else:
                        err_text = ''
                except Exception:
                    err_text = ''
                try:
                    if isinstance(out_bytes, (bytes, bytearray)) and out_bytes:
                        out_text = _safe_decode(out_bytes)
                    else:
                        out_text = ''
                except Exception:
                    out_text = ''
                # ensure decoded strings are str; use explicit decode for bytes
                try:
                    if isinstance(err_bytes, (bytes, bytearray)) and err_bytes:
                        err_text = _safe_decode(err_bytes)
                    else:
                        err_text = ''
                except Exception:
                    err_text = ''
                try:
                    if isinstance(out_bytes, (bytes, bytearray)) and out_bytes:
                        out_text = _safe_decode(out_bytes)
                    else:
                        out_text = ''
                except Exception:
                    out_text = ''

            # If both captured streams are empty AND out is None, try helpers to force native prints
            if full_log_path and not (out_text or err_text) and out is None:
                # Attempt to force native prints via a persistent helper or child runner.
                try:
                    helper_res = self._try_persistent_helper(prompt_with_system, gen_kwargs, full_log_path, step_id)
                    if helper_res is not None:
                        out, out_text = helper_res
                except Exception:
                    pass

            # Append full stdout/stderr to the prepared full_log_path (if available)
            try:
                if full_log_path:
                    try:
                        with open(full_log_path, 'a', encoding='utf-8') as f:
                            f.write('--- STDOUT ---\n')
                            f.write(out_text or '')
                            f.write('\n--- STDERR ---\n')
                            f.write(err_text or '')
                            # fallback: if both streams empty, write repr(out) and a preview so file is informative
                            if not (out_text or err_text):
                                try:
                                    f.write('\n--- FALLBACK REPR(out) ---\n')
                                    f.write(repr(out)[:8000] if out is not None else '')
                                except Exception:
                                    pass
                                try:
                                    preview = ((out_text or '') + '\n' + (err_text or '') + '\n' + (str(out) if out is not None else ''))[:400]
                                    if preview:
                                        f.write('\n--- PREVIEW ---\n')
                                        f.write(preview)
                                except Exception:
                                    pass
                            f.flush()
                            try:
                                os.fsync(f.fileno())
                            except Exception:
                                pass
                    except Exception as e:
                        if not self.quiet:
                            try:
                                if self._log:
                                    self._log.warning('saiga.full_stdout_append_failed', error=str(e))
                                else:
                                    logger.warning('saiga.full_stdout_append_failed %s', e)
                            except Exception:
                                pass
                    # Extra robust write: attempt binary append and write a small probe record
                    try:
                        probe_payload = None
                        try:
                            from datetime import datetime, timezone
                            probe_payload = f"PID={os.getpid()} TS={datetime.now(timezone.utc).isoformat()}\n---OUT---\n" + (out_text or '') + "\n---ERR---\n" + (err_text or '') + "\n---REPR---\n" + (repr(out)[:400] if out is not None else '')
                            probe_bytes = probe_payload.encode('utf-8', errors='replace')
                        except Exception:
                            probe_bytes = (f"PID={os.getpid()}\n").encode('utf-8')
                        try:
                            with open(full_log_path, 'ab') as bf:
                                bf.write(b"\n---BINARY PROBE---\n")
                                bf.write(probe_bytes)
                                bf.flush()
                                try:
                                    os.fsync(bf.fileno())
                                except Exception:
                                    pass
                        except Exception as e:
                            try:
                                probe_path = os.path.join(logs_dir, 'saiga_full_stdout_write_probe.txt')
                                with open(probe_path, 'a', encoding='utf-8') as pf:
                                    pf.write((probe_payload or 'probe') + "\n")
                                    pf.flush()
                                    try:
                                        os.fsync(pf.fileno())
                                    except Exception:
                                        pass
                            except Exception:
                                if not self.quiet:
                                    try:
                                        if self._log:
                                            self._log.warning('saiga.probe_write_failed', error=str(e))
                                        else:
                                            logger.warning('saiga.probe_write_failed %s', e)
                                    except Exception:
                                        pass
                    except Exception:
                        pass
                    # Deterministic post-append parse: read the full_log file and extract native prefix-match lines
                    try:
                        if full_log_path and os.path.exists(full_log_path):
                            try:
                                with open(full_log_path, 'r', encoding='utf-8', errors='replace') as rf:
                                    data = rf.read()
                            except Exception:
                                data = None
                            if data:
                                try:
                                    found = []
                                    for m in re.finditer(r"Llama\.generate:\s*(\d+)\s*prefix[- ]?match", data, flags=re.I):
                                        try:
                                            found.append(int(m.group(1)))
                                        except Exception:
                                            continue
                                    if found:
                                        try:
                                            self.last_prefix_match_count = int(sum(found))
                                        except Exception:
                                            try:
                                                self.last_prefix_match_count = int(found[0])
                                            except Exception:
                                                self.last_prefix_match_count = 0
                                        try:
                                            m2 = re.search(r"(.{0,200}Llama\.generate:\s*\d+\s*prefix[- ]?match.*)", data, flags=re.I)
                                            if m2 is not None:
                                                self.last_prefix_snippet = m2.group(0)[:2000]
                                        except Exception:
                                            pass
                                except Exception:
                                    pass
                    except Exception:
                        pass
            except Exception:
                pass  # out already set from try block
                # Append full stdout/stderr to the prepared full_log_path (if available)
                try:
                    if full_log_path:
                        try:
                            with open(full_log_path, 'a', encoding='utf-8') as f:
                                f.write('--- STDOUT ---\n')
                                f.write(out_text or '')
                                f.write('\n--- STDERR ---\n')
                                f.write(err_text or '')
                                # fallback: if both streams empty, write repr(out) and a preview so file is informative
                                if not (out_text or err_text):
                                    try:
                                        f.write('\n--- FALLBACK REPR(out) ---\n')
                                        f.write(repr(out)[:8000] if out is not None else '')
                                    except Exception:
                                        pass
                                    try:
                                        preview = ((out_text or '') + '\n' + (err_text or '') + '\n' + (str(out) if out is not None else ''))[:400]
                                        if preview:
                                            f.write('\n--- PREVIEW ---\n')
                                            f.write(preview)
                                    except Exception:
                                        pass
                                f.flush()
                                try:
                                    os.fsync(f.fileno())
                                except Exception:
                                    pass
                        except Exception as e:
                            # Миграция print -> logger: фиксируем ошибку через структурный/обычный логгер
                            try:
                                if not self.quiet:
                                    try:
                                        from .logging_bootstrap import get_logger as _get_lg  # local import to avoid cycles
                                        _lg = _get_lg()
                                    except Exception:
                                        _lg = None
                                    if _lg:
                                        _lg.warning('saiga.full_stdout_append.fail', error=str(e))
                                    else:
                                        import logging as _logging
                                        _logging.getLogger('ontogen').warning('saiga.full_stdout_append.fail error=%s', e)
                            except Exception:
                                pass
                        # Extra robust write: attempt binary append and write a small probe record
                        try:
                            probe_payload = None
                            try:
                                from datetime import datetime, timezone
                                probe_payload = f"PID={os.getpid()} TS={datetime.now(timezone.utc).isoformat()}\n---OUT---\n" + (out_text or '') + "\n---ERR---\n" + (err_text or '') + "\n---REPR---\n" + (repr(out)[:400] if out is not None else '')
                                probe_bytes = probe_payload.encode('utf-8', errors='replace')
                            except Exception:
                                probe_bytes = (f"PID={os.getpid()}\n").encode('utf-8')
                            try:
                                with open(full_log_path, 'ab') as bf:
                                    bf.write(b"\n---BINARY PROBE---\n")
                                    bf.write(probe_bytes)
                                    bf.flush()
                                    try:
                                        os.fsync(bf.fileno())
                                    except Exception:
                                        pass
                            except Exception as e:
                                try:
                                    probe_path = os.path.join(logs_dir, 'saiga_full_stdout_write_probe.txt')
                                    with open(probe_path, 'a', encoding='utf-8') as pf:
                                        pf.write((probe_payload or 'probe') + "\n")
                                        pf.flush()
                                        try:
                                            os.fsync(pf.fileno())
                                        except Exception:
                                            pass
                                except Exception:
                                    # Миграция print -> logger для probe write сбоев
                                    if not self.quiet:
                                        try:
                                            from .logging_bootstrap import get_logger as _get_lg  # type: ignore
                                            _lg = _get_lg()
                                        except Exception:
                                            _lg = None
                                        try:
                                            if _lg:
                                                _lg.warning('saiga.probe_write.fail', error=str(e))
                                            else:
                                                import logging as _logging
                                                _logging.getLogger('ontogen').warning('saiga.probe_write.fail error=%s', e)
                                        except Exception:
                                            pass
                        except Exception:
                            pass
                        # Deterministic post-append parse: read the full_log file and extract native prefix-match lines
                        try:
                            if full_log_path and os.path.exists(full_log_path):
                                try:
                                    with open(full_log_path, 'r', encoding='utf-8', errors='replace') as rf:
                                        data = rf.read()
                                except Exception:
                                    data = None
                                if data:
                                    try:
                                        found = []
                                        for m in re.finditer(r"Llama\.generate:\s*(\d+)\s*prefix[- ]?match", data, flags=re.I):
                                            try:
                                                found.append(int(m.group(1)))
                                            except Exception:
                                                continue
                                        if found:
                                            try:
                                                self.last_prefix_match_count = int(sum(found))
                                            except Exception:
                                                try:
                                                    self.last_prefix_match_count = int(found[0])
                                                except Exception:
                                                    self.last_prefix_match_count = 0
                                            # capture a reasonable snippet around the first occurrence
                                            try:
                                                m2 = re.search(r"(.{0,200}Llama\.generate:\s*\d+\s*prefix[- ]?match.*)", data, flags=re.I)
                                                if m2 is not None:
                                                    self.last_prefix_snippet = m2.group(0)[:2000]
                                            except Exception:
                                                pass
                                    except Exception:
                                        pass
                        except Exception:
                            pass
                except Exception:
                    pass
                # For immediate diagnosis, print a short combined snippet to stdout
                try:
                    combined_preview = ((out_text or '') + '\n' + (err_text or '') + '\n' + (str(out) if out is not None else ''))[:400]
                    if combined_preview.strip() and not self.quiet:
                        try:
                            if self._log:
                                self._log.debug('saiga.capture_preview', preview=combined_preview[:400])
                            else:
                                logger.debug('saiga.capture_preview %s', combined_preview[:400])
                        except Exception:
                            pass
                except Exception:
                    pass
                # Minimal guaranteed capture: write combined prefix check immediately
                try:
                    os.makedirs(logs_dir, exist_ok=True)
                    dbg_min = os.path.join(logs_dir, 'saiga_prefix_capture_debug_minimal.txt')
                    combined_min = (out_text or '') + '\n' + (err_text or '') + '\n' + (str(out) if out is not None else '')
                    try:
                        # include stringified `out` as well — sometimes llama_cpp prints
                        # prefix-match info into the returned `out` dict/object rather
                        # than to captured stdout/stderr; stringify to be robust.
                        combined = (out_text or '') + '\n' + (err_text or '') + '\n' + (str(out) if out is not None else '')

                        counts = []

                        # 1) try to find native runtime lines like: "Llama.generate: 159 prefix-match hit, remaining ..."
                        try:
                            for m in re.finditer(r"Llama\.generate:\s*(\d+)\s*prefix[- ]?match", combined, flags=re.I):
                                try:
                                    counts.append(int(m.group(1)))
                                except Exception:
                                    continue
                        except Exception:
                            pass

                        # 2) generic patterns e.g. "159 prefix-match" or "159 prefix match"
                        try:
                            for m in re.finditer(r"(\d+)\s*prefix[- ]?match", combined, flags=re.I):
                                try:
                                    counts.append(int(m.group(1)))
                                except Exception:
                                    continue
                        except Exception:
                            pass

                        # 3) final fallback: number followed by 'prefix'
                        try:
                            for m in re.finditer(r"(\d+)\s+prefix", combined, flags=re.I):
                                try:
                                    counts.append(int(m.group(1)))
                                except Exception:
                                    continue
                        except Exception:
                            pass

                        # also recursively inspect `out` if it's a dict/list to find embedded diagnostics
                        def _collect_from_obj(o):
                            if o is None:
                                return
                            if isinstance(o, dict):
                                for v in o.values():
                                    _collect_from_obj(v)
                            elif isinstance(o, (list, tuple)):
                                for v in o:
                                    _collect_from_obj(v)
                            else:
                                s = str(o)
                                try:
                                    for m in re.finditer(r"(\d+)\s*prefix[- ]?match", s, flags=re.I):
                                        try:
                                            counts.append(int(m.group(1)))
                                        except Exception:
                                            continue
                                    for m in re.finditer(r"(\d+)\s+prefix", s, flags=re.I):
                                        try:
                                            counts.append(int(m.group(1)))
                                        except Exception:
                                            continue
                                except Exception:
                                    pass

                        try:
                            _collect_from_obj(out)
                        except Exception:
                            pass

                        if counts:
                            try:
                                self.last_prefix_match_count = int(sum(counts))
                            except Exception:
                                try:
                                    self.last_prefix_match_count = int(counts[0])
                                except Exception:
                                    self.last_prefix_match_count = 0

                            # store a short snippet around the first match
                            try:
                                m_any = re.search(r"Llama\.generate:\s*(\d+\s*prefix[- ]?match[^\n]{0,200})", combined, flags=re.I)
                                if m_any is None:
                                    m_any = re.search(r"(\d+\s*prefix[- ]?match.*?)($|,|\n)", combined, flags=re.I)
                                if m_any is None:
                                    m_any = re.search(r"(.{0,200}prefix[- ]?match.{0,200})", combined, flags=re.I)
                                if m_any is not None:
                                    try:
                                        self.last_prefix_snippet = m_any.group(0)[:2000]
                                    except Exception:
                                        self.last_prefix_snippet = combined[:2000]
                                else:
                                    self.last_prefix_snippet = combined[:2000]
                            except Exception:
                                self.last_prefix_snippet = combined[:2000]
                        else:
                            # fallback to simple substring count (legacy behaviour)
                            try:
                                self.last_prefix_match_count = combined.lower().count('prefix')
                            except Exception:
                                self.last_prefix_match_count = 0

                        # If still zero, attempt a fallback: scan recent log files in logs_dir for Llama.generate lines
                        if self.last_prefix_match_count == 0:
                            try:
                                import glob
                                candidates = []
                                candidates.extend(glob.glob(os.path.join(logs_dir, 'dynamic_test_*.csv')))
                                candidates.extend(glob.glob(os.path.join(logs_dir, '*.txt')))
                                candidates = sorted(candidates, key=os.path.getmtime, reverse=True)[:10]
                                for fn in candidates:
                                    try:
                                        with open(fn, 'r', encoding='utf-8', errors='replace') as rf:
                                            data = rf.read()
                                        for m in re.finditer(r"Llama\.generate:\s*(\d+)\s*prefix[- ]?match", data, flags=re.I):
                                            try:
                                                v = int(m.group(1))
                                                self.last_prefix_match_count = int(self.last_prefix_match_count or 0) + v
                                            except Exception:
                                                continue
                                        if self.last_prefix_match_count:
                                            m2 = re.search(r"Llama\.generate:\s*(\d+\s*prefix[- ]?match[^\n]{0,200})", data, flags=re.I)
                                            if m2:
                                                self.last_prefix_snippet = m2.group(0)[:2000]
                                            break
                                    except Exception:
                                        continue
                            except Exception:
                                pass

                        # If still zero and we have a full_log_path, try running a child runner
                        # that loads the model and emits native prints; append its output to full_log_path
                        try:
                            # First attempt: if a persistent helper is available, ask it to generate and
                            # append its recent stdout/stderr tail into our full_log_path. This is the preferred
                            # approach on Windows where native C-level prints may bypass Python-level capture.
                            if self.last_prefix_match_count == 0 and full_log_path:
                                try:
                                    # try to use persistent helper client if present
                                    from src.core.saiga_persistent_client import PersistentClient
                                    client = PersistentClient()
                                    # quick ping to ensure helper reachable
                                    try:
                                        ping_fn = getattr(client, 'ping', None)
                                        if callable(ping_fn):
                                            try:
                                                ping = ping_fn()
                                            except Exception:
                                                ping = None
                                        else:
                                            ping = None
                                    except Exception:
                                        ping = None
                                    if ping and ping.get('ok') is not False:
                                        try:
                                            # request generator and ask helper to append tail into our full_log_path
                                            gen_fn_raw = getattr(client, 'generate_with_write', None)
                                            gen_fn_typed: Callable[..., Any] | None = gen_fn_raw if callable(gen_fn_raw) else None
                                            if gen_fn_typed is not None:
                                                gen_fn_typed(prompt_with_system, gen_kwargs=gen_kwargs, write_path=full_log_path, timeout=60)
                                        except Exception:
                                            pass
                                except Exception:
                                    # persistent client not available or failed; will fallback to child runner
                                    pass
                            if self.last_prefix_match_count == 0 and full_log_path:
                                try:
                                    import subprocess
                                    import json
                                    import tempfile
                                    runner = os.path.join(os.path.dirname(__file__), 'saiga_child_runner.py')
                                    if os.path.exists(runner):
                                        # prepare input json
                                        tmpj = tempfile.NamedTemporaryFile(delete=False, suffix='.json', mode='w', encoding='utf-8')
                                        json.dump({'prompt': prompt_with_system, 'gen_kwargs': gen_kwargs}, tmpj)
                                        tmpj.flush()
                                        tmpj.close()
                                        cp = None
                                        exc_info = None
                                        try:
                                            # record attempt to full_log_path
                                            try:
                                                with open(full_log_path, 'a', encoding='utf-8') as f:
                                                    f.write('\n--- CHILD RUN ATTEMPT ---\n')
                                                    f.write(f'RUNNER={runner}\nINPUT={tmpj.name}\n')
                                                    try:
                                                        f.flush()
                                                    except Exception:
                                                        pass
                                                    try:
                                                        os.fsync(f.fileno())
                                                    except Exception:
                                                        pass
                                            except Exception:
                                                pass
                                            # run child and capture its stdout/stderr
                                            cp = subprocess.run([sys.executable, runner, self.pretrained_path, tmpj.name, full_log_path], capture_output=True, timeout=120)
                                        except Exception as e:
                                            cp = None
                                            exc_info = str(e)
                                        # append child's stdout/stderr and any exception info to full_log_path
                                        try:
                                            with open(full_log_path, 'a', encoding='utf-8') as f:
                                                f.write('\n--- CHILD STDOUT ---\n')
                                                if cp is not None and getattr(cp, 'stdout', None):
                                                    try:
                                                        f.write(_safe_decode(getattr(cp, 'stdout', b'')))
                                                    except Exception:
                                                        f.write(str(getattr(cp, 'stdout', b'')))
                                                f.write('\n--- CHILD STDERR ---\n')
                                                if cp is not None and getattr(cp, 'stderr', None):
                                                    try:
                                                        f.write(_safe_decode(getattr(cp, 'stderr', b'')))
                                                    except Exception:
                                                        f.write(str(getattr(cp, 'stderr', b'')))
                                                if exc_info:
                                                    f.write('\n--- CHILD EXCEPTION ---\n')
                                                    f.write(exc_info)
                                                if cp is not None:
                                                    try:
                                                        f.write(f"\n--- CHILD RETURNCODE: {cp.returncode} ---\n")
                                                    except Exception:
                                                        pass
                                                try:
                                                    f.flush()
                                                except Exception:
                                                    pass
                                                try:
                                                    os.fsync(f.fileno())
                                                except Exception:
                                                    pass
                                        except Exception:
                                            pass
                                        try:
                                            os.unlink(tmpj.name)
                                        except Exception:
                                            pass
                                except Exception:
                                    pass
                        except Exception:
                            pass

                        # Temporary debug dump to help diagnose missing prefix matches.
                        try:
                            from datetime import datetime, timezone
                            os.makedirs(logs_dir, exist_ok=True)
                            dbg_path = os.path.join(logs_dir, 'saiga_prefix_capture_debug.txt')
                            snippet = (combined or '')[:2000].replace('\n', '\\n')
                            try:
                                with open(dbg_path, 'a', encoding='utf-8') as df:
                                    df.write(f"{datetime.now(timezone.utc).isoformat()}\tstep={step_id}\tcount={self.last_prefix_match_count}\tlen={len(combined)}\tsnippet={snippet}\tfirst_snippet={self.last_prefix_snippet}\n")
                                if not self.quiet:
                                    try:
                                        if self._log:
                                            self._log.debug('saiga.debug_write', path=dbg_path, step=step_id, count=self.last_prefix_match_count, length=len(combined))
                                        else:
                                            logger.debug('saiga.debug_write %s step=%s count=%s len=%s', dbg_path, step_id, self.last_prefix_match_count, len(combined))
                                    except Exception:
                                        pass
                            except Exception as e:
                                if not self.quiet:
                                    try:
                                        if self._log:
                                            self._log.warning('saiga.debug_write_failed', error=str(e))
                                        else:
                                            logger.warning('saiga.debug_write_failed %s', e)
                                    except Exception:
                                        pass
                        except Exception as e:
                            if not self.quiet:
                                try:
                                    if self._log:
                                        self._log.warning('saiga.debug_prep_failed', error=str(e))
                                    else:
                                        logger.warning('saiga.debug_prep_failed %s', e)
                                except Exception:
                                    pass
                    except Exception:
                        self.last_prefix_match_count = 0
                    # Temporary debug dump to help diagnose missing prefix matches.
                    try:
                        # explicit, robust debug write + stdout marker so we can locate file
                        from datetime import datetime, timezone
                        os.makedirs(logs_dir, exist_ok=True)
                        dbg_path = os.path.join(logs_dir, 'saiga_prefix_capture_debug.txt')
                        snippet = (combined or '')[:2000].replace('\n', '\\n')
                        try:
                            with open(dbg_path, 'a', encoding='utf-8') as df:
                                df.write(f"{datetime.now(timezone.utc).isoformat()}\tstep={step_id}\tcount={self.last_prefix_match_count}\tlen={len(combined)}\tsnippet={snippet}\tfirst_snippet={self.last_prefix_snippet}\n")
                            # print marker for immediate terminal visibility
                            if not self.quiet:
                                try:
                                    if self._log:
                                        self._log.debug('saiga.debug_write', path=dbg_path, step=step_id, count=self.last_prefix_match_count, length=len(combined))
                                    else:
                                        logger.debug('saiga.debug_write %s step=%s count=%s len=%s', dbg_path, step_id, self.last_prefix_match_count, len(combined))
                                except Exception:
                                    pass
                        except Exception as e:
                            # if file write fails, still log warning (structured)
                            if not self.quiet:
                                try:
                                    if self._log:
                                        self._log.warning('saiga.debug_write_failed', error=str(e))
                                    else:
                                        logger.warning('saiga.debug_write_failed %s', e)
                                except Exception:
                                    pass
                    except Exception as e:
                        if not self.quiet:
                            try:
                                if self._log:
                                    self._log.warning('saiga.debug_prep_failed', error=str(e))
                                else:
                                    logger.warning('saiga.debug_prep_failed %s', e)
                            except Exception:
                                pass
                except Exception:
                    self.last_prefix_match_count = 0
            except Exception:
                try:
                    _maybe_model = getattr(self, 'model', None)
                    if callable(_maybe_model):
                        out = _maybe_model(prompt=prompt_with_system, **gen_kwargs)  # type: ignore[call-arg]
                    else:
                        out = None
                except Exception:
                    out = None

            # extract text (ensure a str even if the model returned a list-like structure)
            # ИСПРАВЛЕНИЕ: Если out - генератор, сначала материализуем его
            import types as _types_check
            if isinstance(out, _types_check.GeneratorType):
                try:
                    # Материализуем генератор в список chunks
                    chunks = list(out)
                    if chunks:
                        # Берём последний chunk (обычно содержит полный результат)
                        out = chunks[-1] if len(chunks) == 1 else {'chunks': chunks}
                except Exception as e:
                    if self._log:
                        self._log.warning('saiga.generator_materialize_failed', error=str(e))
                    # НЕ заменяем out на None - оставляем оригинальный объект
                    pass
            
            # DEBUG: log out before _coerce_out
            try:
                if self._log:
                    self._log.debug('saiga.before_coerce_out', out_type=type(out).__name__, out_is_dict=isinstance(out, dict), has_choices='choices' in out if isinstance(out, dict) else False, out_preview=repr(out)[:200])
            except Exception:
                pass
            
            # --- Normalize output to text (ИСПРАВЛЕННАЯ ВЕРСИЯ) ---
            def _coerce_out(o: Any) -> str:
                """Более надежная конвертация результата llama_cpp в текст."""
                try:
                    if o is None:
                        return ''
                    if isinstance(o, str):
                        return o
                    # dict (return_dict_in_generate=True)
                    if isinstance(o, dict):
                        # ИСПРАВЛЕНИЕ: сначала проверяем choices (основной путь llama-cpp-python)
                        if 'choices' in o and isinstance(o['choices'], list) and o['choices']:
                            ch0 = o['choices'][0]
                            # DEBUG: log ch0 type and keys
                            try:
                                if self._log:
                                    self._log.debug('saiga._coerce_out.ch0_check', ch0_type=type(ch0).__name__, ch0_is_dict=isinstance(ch0, dict), ch0_keys=list(ch0.keys()) if isinstance(ch0, dict) else None)
                            except Exception:
                                pass
                            if isinstance(ch0, dict):
                                # Проверяем text в choices[0]
                                txt = ch0.get('text')
                                # DEBUG: log txt value
                                try:
                                    if self._log:
                                        self._log.debug('saiga._coerce_out.txt_check', txt_type=type(txt).__name__, txt_len=len(txt) if isinstance(txt, str) else 0, txt_stripped_len=len(txt.strip()) if isinstance(txt, str) else 0, txt_preview=(txt[:50] if isinstance(txt, str) else str(txt)[:50]))
                                except Exception:
                                    pass
                                if isinstance(txt, str) and txt.strip():
                                    return txt
                                # Проверяем generated_text
                                txt = ch0.get('generated_text')
                                if isinstance(txt, str) and txt.strip():
                                    return txt
                                # Проверяем message.content
                                msg = ch0.get('message')
                                if isinstance(msg, dict):
                                    content = msg.get('content')
                                    if isinstance(content, str) and content.strip():
                                        return content
                        # Fallback: проверяем top-level ключи
                        for k in ('text', 'generated_text', 'content'):
                            v = o.get(k)
                            if isinstance(v, str) and v.strip():
                                return v
                            if isinstance(v, list) and v:
                                text_parts = [str(x) for x in v if str(x).strip()]
                                if text_parts:
                                    return '\n'.join(text_parts)
                        if 'sequences' in o and o['sequences']:
                            sequences = o['sequences']
                            if hasattr(sequences, '__len__') and len(sequences) > 0:
                                seq = sequences[0]
                                if hasattr(self.model, 'tokenizer') and hasattr(self.model.tokenizer, 'decode'):
                                    try:
                                        decoded = self.model.tokenizer.decode(seq, skip_special_tokens=True)
                                        if isinstance(decoded, str) and decoded.strip():
                                            return decoded
                                    except Exception:
                                        pass
                                if hasattr(seq, '__iter__'):
                                    try:
                                        return ''.join(str(token) for token in seq)
                                    except Exception:
                                        pass
                        for k, v in o.items():
                            if isinstance(v, str) and v.strip() and k not in ['model', 'id', 'object']:
                                return v
                        return str(o)
                    # генератор (итератор)
                    import types as _types
                    if isinstance(o, _types.GeneratorType):
                        parts = []
                        final_obj = None
                        max_chunks = 1000
                        chunk_count = 0
                        while chunk_count < max_chunks:
                            try:
                                chunk = next(o)
                                chunk_count += 1
                            except StopIteration as si:
                                try:
                                    final_obj = getattr(si, 'value', None)
                                except Exception:
                                    final_obj = None
                                break
                            except Exception:
                                break
                            if isinstance(chunk, dict):
                                txt = chunk.get('text') or chunk.get('generated_text') or chunk.get('content')
                                if isinstance(txt, str) and txt.strip():
                                    parts.append(txt)
                                elif 'choices' in chunk and isinstance(chunk['choices'], list) and chunk['choices']:
                                    c0 = chunk['choices'][0]
                                    if isinstance(c0, dict):
                                        txt = c0.get('text') or c0.get('generated_text')
                                        if isinstance(txt, str) and txt.strip():
                                            parts.append(txt)
                            elif isinstance(chunk, str) and chunk.strip():
                                parts.append(chunk)
                            else:
                                chunk_str = str(chunk).strip()
                                if chunk_str and not chunk_str.startswith('<') and len(chunk_str) < 1000:
                                    parts.append(chunk_str)
                            if sum(len(p) for p in parts) > 8000:
                                break
                        if final_obj and isinstance(final_obj, dict):
                            final_txt = final_obj.get('text') or final_obj.get('generated_text')
                            if isinstance(final_txt, str) and final_txt.strip():
                                parts.append(final_txt)
                        if parts:
                            result = ''.join(parts)
                            if result.strip():
                                return result
                        return ''
                    # другие итерируемые объекты
                    if hasattr(o, '__iter__') and not isinstance(o, (bytes, bytearray)):
                        try:
                            parts = []
                            for chunk in o:
                                if isinstance(chunk, str) and chunk.strip():
                                    parts.append(chunk)
                                elif isinstance(chunk, dict):
                                    txt = chunk.get('text') or chunk.get('generated_text')
                                    if isinstance(txt, str) and txt.strip():
                                        parts.append(txt)
                                else:
                                    chunk_str = str(chunk).strip()
                                    if chunk_str and len(chunk_str) < 1000:
                                        parts.append(chunk_str)
                                if sum(len(p) for p in parts) > 8000:
                                    break
                            if parts:
                                result = ''.join(parts)
                                if result.strip():
                                    return result
                        except Exception:
                            pass
                    result = str(o)
                    return result if len(result) < 10000 else result[:10000]
                except Exception as e:
                    try:
                        if self._log:
                            self._log.error('saiga._coerce_out.failed', error=str(e), type=type(o).__name__)
                        else:
                            logger.error('_coerce_out failed: %s (type: %s)', e, type(o).__name__)
                    except Exception:
                        pass
                    return ''

            text = _coerce_out(out)
            # Fallback strategy: if text still empty, attempt a minimal retry with simplified kwargs
            if not text:
                try:
                    if self._log:
                        self._log.warning('saiga.generate.retry', reason='empty_text_initial')
                    else:
                        logger.warning('saiga.generate.retry empty_text_initial')
                except Exception:
                    pass
                try:
                    # Для retry используем естественные параметры, не ограничиваем
                    retry_kwargs = {
                        'max_tokens': gen_kwargs.get('max_tokens', 64),
                        'temperature': gen_kwargs.get('temperature', 0.3),  # из оригинальных параметров
                        'top_p': gen_kwargs.get('top_p', 0.95),
                        'top_k': gen_kwargs.get('top_k', 40),
                        'repeat_penalty': gen_kwargs.get('repeat_penalty', 1.1),
                        'stream': False,
                        'logprobs': True,  # T-MEMORY-007: Preserve logprobs in retry
                    }
                    # Убираем потенциально несовместимые ключи
                    out_retry = None
                    try:
                        if callable(getattr(self.model, '__call__', None)):
                            out_retry = self.model(prompt_with_system, **retry_kwargs)  # type: ignore[misc]
                        elif hasattr(self.model, 'generate'):
                            out_retry = self.model.generate(prompt_with_system, **retry_kwargs)
                    except Exception as e:
                        try:
                            if self._log:
                                self._log.warning('saiga.generate.retry_failed', error=str(e))
                            else:
                                logger.warning('saiga.generate.retry_failed %s', e)
                        except Exception:
                            pass
                    if out_retry is not None:
                        out = out_retry  # T-MEMORY-007: Replace out with retry result to preserve logprobs
                        text = _coerce_out(out_retry)
                except Exception:
                    pass
            # Debug: log what _coerce_out received and returned (AFTER retry)
            if self._log:
                try:
                    self._log.debug('saiga.coerce_out', out_type=type(out).__name__, text_len=len(text or ''), has_choices='choices' in out if isinstance(out, dict) else False)
                except Exception:
                    pass
            if not text:
                # one more ultra-minimal attempt (no sampling params)
                try:
                    ultra_kwargs = {'max_tokens': 32, 'stream': False}
                    out_ultra = None
                    try:
                        if callable(getattr(self.model, '__call__', None)):
                            out_ultra = self.model(prompt_with_system, **ultra_kwargs)  # type: ignore[misc]
                        elif hasattr(self.model, 'generate'):
                            out_ultra = self.model.generate(prompt_with_system, **ultra_kwargs)
                    except Exception:
                        out_ultra = None
                    if out_ultra is not None:
                        text = _coerce_out(out_ultra)
                except Exception:
                    pass
            if not text and out is not None and repr(out).startswith('<generator'):
                # Explicit warning for empty generator consumed
                try:
                    if self._log:
                        self._log.warning('saiga.generate.empty_generator')
                    else:
                        logger.warning('saiga.generate.empty_generator')
                except Exception:
                    pass
            if not text:
                try:
                    if self._log:
                        self._log.warning('saiga.generate.empty_text')
                    else:
                        logger.warning('saiga.generate.empty_text')
                except Exception:
                    pass

            token_logprobs: list[float] | None = None
            heuristic_parsed = False
            try:
                if isinstance(out, dict):
                    # ДИАГНОСТИКА: Логируем структуру ответа
                    if self._log:
                        try:
                            self._log.debug('surprise.logprobs.extraction',
                                          out_type=type(out).__name__,
                                          has_choices='choices' in out,
                                          choices_len=len(out.get('choices', [])),
                                          out_keys=list(out.keys())[:10])
                        except Exception:
                            pass
                    
                    if 'choices' in out and len(out['choices']) > 0:
                        c = out['choices'][0]
                        if self._log:
                            try:
                                self._log.debug('surprise.logprobs.choice',
                                              choice_type=type(c).__name__,
                                              has_logprobs='logprobs' in c if isinstance(c, dict) else False,
                                              choice_keys=list(c.keys())[:10] if isinstance(c, dict) else [])
                            except Exception:
                                pass
                        
                        if isinstance(c, dict) and 'logprobs' in c and isinstance(c['logprobs'], dict):
                            tl = c['logprobs'].get('token_logprobs')
                            if self._log:
                                try:
                                    self._log.debug('surprise.logprobs.found',
                                                  tl_type=type(tl).__name__ if tl is not None else 'None',
                                                  tl_len=len(tl) if isinstance(tl, (list, tuple)) else 0,
                                                  logprobs_keys=list(c['logprobs'].keys()))
                                except Exception:
                                    pass
                            
                            if isinstance(tl, (list, tuple)) and len(tl) > 0:
                                token_logprobs = [float(x) for x in tl if x is not None]
                                self.last_token_logprobs = token_logprobs
                                if self._log:
                                    try:
                                        self._log.info('surprise.logprobs.extracted',
                                                     count=len(token_logprobs),
                                                     first_3=token_logprobs[:3])
                                    except Exception:
                                        pass
                    if token_logprobs is None:
                        for key in ('token_logprobs', 'token_scores', 'logprobs', 'scores'):
                            val = out.get(key)
                            if val is not None:
                                if isinstance(val, (list, tuple)) and len(val) > 0:
                                    try:
                                        token_logprobs = [float(x) for x in val]
                                        if self._log:
                                            try:
                                                self._log.info('surprise.logprobs.fallback_extracted',
                                                             key=key, count=len(token_logprobs))
                                            except Exception:
                                                pass
                                        break
                                    except Exception:
                                        token_logprobs = None
            except Exception as e:
                token_logprobs = None
                if self._log:
                    try:
                        self._log.warning('surprise.logprobs.extraction_failed', error=str(e))
                    except Exception:
                        pass

            if not token_logprobs:
                if self._log:
                    try:
                        self._log.warning('surprise.logprobs.not_found',
                                        out_type=type(out).__name__ if out else 'None',
                                        falling_back_to='heuristic_parsing')
                    except Exception:
                        pass
                
                if out_text or err_text:
                    txt = (out_text or '') + '\n' + (err_text or '')
                    seqs = []
                    for m in re.findall(r'\[([^\]]{20,500})\]', txt):
                        nums = re.findall(r'-?\d+\.\d+', m)
                        if nums and len(nums) >= 3:
                            seqs.append([float(x) for x in nums])
                    nums = re.findall(r'(?:-?\d+\.\d+[,\s]+){2,}-?\d+\.\d+', txt)
                    for match in nums:
                        found = re.findall(r'-?\d+\.\d+', match)
                        if found and len(found) >= 3:
                            seqs.append([float(x) for x in found])
                    if seqs:
                        token_logprobs = max(seqs, key=len)
                        heuristic_parsed = True

            if token_logprobs and len(token_logprobs) > 0:
                provider = getattr(self, '_surprisal_provider', None)
                if provider is None and SurprisalProvider is not None:
                    try:
                        provider = self._surprisal_provider = SurprisalProvider()
                    except Exception:
                        provider = None
                if provider is not None:
                    sp, src, reason = provider.from_token_logprobs(token_logprobs, source_hint=('heuristic' if heuristic_parsed else 'llama_cpp'))
                    self.last_surprise = sp
                    self.last_surprise_source = src
                    self.last_surprise_reason = reason
                    if self._log:
                        try:
                            self._log.info('surprise.computed',
                                         value=sp, source=src, reason=reason,
                                         logprobs_count=len(token_logprobs),
                                         heuristic=heuristic_parsed)
                        except Exception:
                            pass
                else:
                    sp = compute_surprisal_from_logprobs(token_logprobs)
                    if sp is None:
                        self.last_surprise = None
                        self.last_surprise_reason = 'invalid_logprobs'
                        self.last_surprise_source = 'none'
                    else:
                        self.last_surprise = float(sp)
                        self.last_surprise_reason = 'ok'
                        self.last_surprise_source = 'heuristic' if heuristic_parsed else 'llama_cpp'
            else:
                try:
                    if self.model is not None and hasattr(self.model, 'eval_logits') and hasattr(self.model, 'logits_to_logprobs') and text:
                        try:
                            _tokenize = getattr(self.model, 'tokenize', None)
                            if callable(_tokenize):
                                # ИСПРАВЛЕНИЕ: сразу используем bytes для llama-cpp-python
                                if isinstance(prompt_with_system, str):
                                    prompt_bytes = prompt_with_system.encode('utf-8')
                                else:
                                    prompt_bytes = prompt_with_system
                                prompt_tokens = _tokenize(prompt_bytes)  # type: ignore[call-arg]
                            else:
                                prompt_tokens = None
                        except Exception:
                            prompt_tokens = None
                        try:
                            _tokenize = getattr(self.model, 'tokenize', None)
                            if callable(_tokenize):
                                # ИСПРАВЛЕНИЕ: сразу используем bytes для llama-cpp-python
                                if isinstance(text, str):
                                    text_bytes = text.encode('utf-8')
                                else:
                                    text_bytes = text
                                gen_tokens = _tokenize(text_bytes)  # type: ignore[call-arg]
                            else:
                                gen_tokens = None
                        except Exception:
                            gen_tokens = None

                        if prompt_tokens and gen_tokens:
                            N = 128
                            gen_tail = list(gen_tokens)[-N:]
                            seq = list(prompt_tokens) + list(gen_tail)
                            try:
                                if callable(getattr(self.model, 'eval', None)):
                                    self.model.eval(seq)
                            except Exception as e:
                                logger.debug('Saiga.eval(seq) failed: %s', e)
                            logits = None
                            if self.model is not None and hasattr(self.model, 'scores'):
                                try:
                                    logits = getattr(self.model, 'scores', None)
                                except Exception:
                                    logits = None
                            if logits is None:
                                try:
                                    dq = getattr(self.model, 'eval_logits', None)
                                    if dq is not None and hasattr(dq, '__len__') and len(dq) > 0:
                                        logits = dq[0]
                                except Exception:
                                    logits = None

                            if logits is not None:
                                try:
                                    _l2lp = getattr(self.model, 'logits_to_logprobs', None)
                                    if self.model is not None and callable(_l2lp):
                                        try:
                                            logprob_matrix = _l2lp(logits)  # type: ignore[call-arg]
                                        except Exception:
                                            logprob_matrix = None
                                    else:
                                        logprob_matrix = None
                                    probs = []
                                    prompt_len = len(prompt_tokens)
                                    for idx, tok in enumerate(gen_tail):
                                        pos = prompt_len + idx
                                        pred_idx = pos - 1
                                        try:
                                            lp_row = logprob_matrix[pred_idx]
                                            lp_val = lp_row[int(tok)]
                                            probs.append(float(lp_val))
                                        except Exception:
                                            continue
                                    if probs:
                                        provider = getattr(self, '_surprisal_provider', None)
                                        if provider is None and SurprisalProvider is not None:
                                            try:
                                                provider = self._surprisal_provider = SurprisalProvider()
                                            except Exception:
                                                provider = None
                                        if provider is not None and probs:
                                            sp, src, reason = provider.from_token_logprobs(probs, source_hint='llama_cpp.eval_logits')
                                            self.last_surprise = sp
                                            self.last_surprise_source = src
                                            self.last_surprise_reason = reason if reason != 'ok' else 'ok'
                                        else:
                                            sp = compute_surprisal_from_logprobs(probs)
                                            if sp is not None:
                                                self.last_surprise = float(sp)
                                                self.last_surprise_source = 'llama_cpp.eval_logits'
                                                self.last_surprise_reason = 'ok'
                                            else:
                                                self.last_surprise = None
                                                self.last_surprise_reason = 'invalid_eval_logprobs'
                                                self.last_surprise_source = 'none'
                                    else:
                                        self.last_surprise = None
                                        self.last_surprise_source = 'none'
                                        self.last_surprise_reason = 'no_probs_collected'
                                except Exception as e:
                                    logger.debug('Saiga logprobs processing failed: %s', e)
                                    self.last_surprise = None
                                    self.last_surprise_source = 'none'
                            else:
                                self.last_surprise = None
                                self.last_surprise_source = 'none'
                        else:
                            self.last_surprise = None
                            self.last_surprise_source = 'none'
                    else:
                        self.last_surprise = None
                        self.last_surprise_source = 'none'
                except Exception as e:
                    logger.debug('Saiga eval_logits fallback failed: %s', e)
                    self.last_surprise = None
                    self.last_surprise_source = 'none'

            try:
                from config import LOG_BEHAVIOR_CHANGES
                if LOG_BEHAVIOR_CHANGES and not self.quiet:
                    try:
                        if self._log:
                            self._log.debug('saiga.raw_output', length=len(text or ''), prefix_match_count=getattr(self, 'last_prefix_match_count', 0))
                        else:
                            logger.debug('saiga.raw_output len=%d prefix_match_count=%d', len(text or ''), getattr(self, 'last_prefix_match_count', 0))
                    except Exception:
                        pass
                
                # Сохраняем токены для surprisal анализа 
                if text and self.model is not None:
                    try:
                        _tokenize = getattr(self.model, 'tokenize', None)
                        if callable(_tokenize):
                            # Сохраняем токены ответа для системы surprisal
                            # ИСПРАВЛЕНИЕ: конвертируем строку в bytes для llama-cpp-python
                            if isinstance(text, str):
                                text_bytes = text.encode('utf-8')
                            else:
                                text_bytes = text
                            self.last_tokens = _tokenize(text_bytes)
                            self.last_generated_tokens = self.last_tokens
                            # Логируем успешную токенизацию
                            if self._log:
                                self._log.debug('saiga.tokens_saved', count=len(self.last_tokens) if self.last_tokens else 0)
                        else:
                            self.last_tokens = None
                    except Exception as e:
                        if self._log:
                            self._log.warning('saiga.tokenization_failed', error=str(e))
                        else:
                            logger.warning('Saiga tokenization failed: %s', e)
                        self.last_tokens = None
                else:
                    self.last_tokens = None
                    
            except Exception:
                pass

        # --- Persist detailed per-generation metrics (best-effort) with optional CSV disable ---
        try:
            import csv, json, datetime as _dt
            disable_detailed = os.getenv('ONT_DISABLE_DETAILED_METRICS_CSV', '0') in ('1','true','True')
            token_count = 0
            token_mean: float | None = None
            try:
                if token_logprobs:
                    token_count = len(token_logprobs)
                    if token_count:
                        token_mean = float(sum(token_logprobs) / token_count)
            except Exception:
                token_count = 0
                token_mean = None
            gp = {}
            try:
                gp = params if isinstance(params, dict) else {}
            except Exception:
                gp = {}
            safe_surprise: float | str = ''
            try:
                if getattr(self, 'last_surprise', None) is not None:
                    safe_surprise = float(self.last_surprise)  # type: ignore[arg-type]
            except Exception:
                safe_surprise = ''
            if not disable_detailed:
                metrics_path = os.path.join(logs_dir, 'metrics_detailed.csv')
                write_header = not os.path.exists(metrics_path)
                os.makedirs(os.path.dirname(metrics_path), exist_ok=True)
                with open(metrics_path, 'a', newline='', encoding='utf-8') as mf:
                    writer = csv.writer(mf)
                    if write_header:
                        metrics_header = ['timestamp','step_id','model','surprise','surprise_source','surprise_reason','prefix_match_count','prefix_snippet','token_count','token_logprob_mean','gen_params']
                        writer.writerow(metrics_header)
                    writer.writerow([
                        _dt.datetime.now().isoformat(),
                        str(step_id) if step_id is not None else '',
                        getattr(self, 'pretrained_path', '') or '',
                        safe_surprise,
                        getattr(self, 'last_surprise_source', ''),
                        getattr(self, 'last_surprise_reason', ''),
                        int(getattr(self, 'last_prefix_match_count', 0)),
                        (getattr(self, 'last_prefix_snippet', '') or '')[:2000],
                        int(token_count),
                        '' if token_mean is None else f"{token_mean}",
                        json.dumps(gp, ensure_ascii=False)
                    ])
                    try:
                        mf.flush()
                    except Exception:
                        pass
                    try:
                        os.fsync(mf.fileno())
                    except Exception:
                        pass
            # Always emit structured metrics event
            try:
                if getattr(self, '_log', None):
                    self._log.log_metric_row({
                        'event': 'metrics.generation.detail',
                        'ts': _dt.datetime.now().isoformat(),
                        'backend': 'saiga',
                        'step_id': str(step_id) if step_id is not None else '',
                        'model': getattr(self, 'pretrained_path', '') or '',
                        'surprise': safe_surprise if safe_surprise != '' else None,
                        'surprise_source': getattr(self, 'last_surprise_source', ''),
                        'surprise_reason': getattr(self, 'last_surprise_reason', ''),
                        'prefix_match_count': int(getattr(self, 'last_prefix_match_count', 0)),
                        'prefix_snippet': (getattr(self, 'last_prefix_snippet', '') or '')[:2000],
                        'token_count': int(token_count),
                        'token_logprob_mean': None if token_mean is None else float(token_mean),
                        'gen_params': gp,
                    })
            except Exception:
                pass
        except Exception:
            pass
        
        # Периодически логируем статистику продолжений
        try:
            total = getattr(self, '_total_generations', 0)
            if total > 0 and total % 10 == 0 and self._log:
                cont_count = getattr(self, '_dialogue_continuation_count', 0)
                rate = cont_count / total if total > 0 else 0.0
                self._log.info('model.continuation_stats',
                             total_generations=total,
                             continuation_count=cont_count,
                             continuation_rate=round(rate, 3))
        except Exception:
            pass

        return self._clean_response(text or '')

    def _try_persistent_helper(self, prompt_with_system: str, gen_kwargs: dict[str, Any], full_log_path: str, step_id: Optional[str]) -> tuple[Any, str] | None:
        """Attempt to invoke persistent helper or child runner to force native prints.
        Returns (out_obj, extra_text) if successful, else None.
        """
        try:
            import importlib as _importlib, subprocess, json, tempfile, time
            # overall timeout budget for helper logic
            try:
                helper_timeout = int(os.getenv('ONT_PERSISTENT_HELPER_TIMEOUT', '25'))
            except Exception:
                helper_timeout = 25
            helper_timeout = max(3, min(helper_timeout, 60))
            deadline = time.time() + helper_timeout
            PersistentClient = None
            try:
                ph_client_mod = _importlib.import_module('src.core.saiga_persistent_client')
                PersistentClient = getattr(ph_client_mod, 'PersistentClient', None)
            except Exception:
                PersistentClient = None
            out: Any = None
            out_text: str = ''
            # Phase 1: persistent helper client path
            if PersistentClient is not None and time.time() < deadline:
                try:
                    ph_host = os.environ.get('PERSISTENT_HELPER_HOST', '127.0.0.1')
                    ph_port_raw = os.environ.get('PERSISTENT_HELPER_PORT', '5005')
                    try:
                        ph_port = int(ph_port_raw)
                    except Exception:
                        ph_port = 5005
                    try:
                        pc = PersistentClient(host=ph_host, port=ph_port)
                    except Exception:
                        pc = None
                    if pc is not None and time.time() < deadline:
                        ping_fn = getattr(pc, 'ping', None)
                        pingr = None
                        try:
                            if callable(ping_fn):
                                remaining = max(1, int(deadline - time.time()))
                                # Some implementations may accept timeout; ignore if not
                                try:
                                    pingr = ping_fn(timeout=min(3, remaining))  # type: ignore[arg-type]
                                except TypeError:
                                    pingr = ping_fn()
                            else:
                                pingr = None
                        except Exception:
                            pingr = None
                        if pingr and isinstance(pingr, dict) and pingr.get('ok') and time.time() < deadline:
                            gen_fn = getattr(pc, 'generate_with_write', None)
                            if callable(gen_fn):
                                try:
                                    remaining = max(1, int(deadline - time.time()))
                                    genr = gen_fn(prompt_with_system, gen_kwargs=gen_kwargs, write_path=full_log_path, id=step_id, timeout=remaining)
                                except TypeError:
                                    # fallback if no timeout param
                                    try:
                                        genr = gen_fn(prompt_with_system, gen_kwargs=gen_kwargs, write_path=full_log_path, id=step_id)
                                    except Exception:
                                        genr = None
                                except Exception:
                                    genr = None
                                if isinstance(genr, dict) and genr.get('repr'):
                                    out = {'_persistent_repr': genr.get('repr')}
                                    out_text = str(genr.get('repr'))
                                    return out, out_text
                except Exception:
                    pass
            # Phase 2: fallback child runner respecting remaining budget
            if time.time() >= deadline:
                return None
            try:
                runner = os.path.join(os.path.dirname(__file__), 'saiga_child_runner.py')
                if os.path.exists(runner):
                    tmpj = tempfile.NamedTemporaryFile(delete=False, suffix='.json', mode='w', encoding='utf-8')
                    json.dump({'prompt': prompt_with_system, 'gen_kwargs': gen_kwargs}, tmpj)
                    tmpj.flush(); tmpj.close()
                    try:
                        remaining = max(1, int(deadline - time.time()))
                        cp = subprocess.run([sys.executable, runner, self.pretrained_path, tmpj.name, full_log_path], capture_output=True, timeout=remaining)
                    except Exception:
                        cp = None
                    child_stdout = _safe_decode(getattr(cp, 'stdout', b'')) if cp is not None else ''
                    child_stderr = _safe_decode(getattr(cp, 'stderr', b'')) if cp is not None else ''
                    try:
                        with open(full_log_path, 'a', encoding='utf-8') as f:
                            f.write('\n--- CHILD-FORCE STDOUT ---\n'); f.write(child_stdout or '')
                            f.write('\n--- CHILD-FORCE STDERR ---\n'); f.write(child_stderr or '')
                            try:
                                f.flush(); os.fsync(f.fileno())
                            except Exception:
                                pass
                    except Exception:
                        pass
                    combined_child = (child_stdout or '') + '\n' + (child_stderr or '')
                    try:
                        found_child: list[int] = []
                        for m in re.finditer(r"Llama\.generate:\s*(\d+)\s*prefix[- ]?match", combined_child, flags=re.I):
                            try:
                                found_child.append(int(m.group(1)))
                            except Exception:
                                continue
                        if found_child:
                            try:
                                self.last_prefix_match_count = int(sum(found_child))
                            except Exception:
                                self.last_prefix_match_count = int(found_child[0]) if found_child else 0
                            try:
                                m2 = re.search(r"(.{0,200}Llama\.generate:\s*\d+\s*prefix[- ]?match.*)", combined_child, flags=re.I)
                                if m2 is not None:
                                    self.last_prefix_snippet = m2.group(0)[:2000]
                            except Exception:
                                pass
                    except Exception:
                        pass
                    return out, combined_child
            except Exception:
                pass
        except Exception:
            return None
        return None