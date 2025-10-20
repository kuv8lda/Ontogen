#!/usr/bin/env python3
"""Child runner that loads llama_cpp model and runs a single generate call.
Usage: saiga_child_runner.py <model_path> <input_json> <out_repr_path>

This script attempts to force native backend diagnostics to appear on stdout/stderr
by exhausting any generator returned by `model.generate`. It writes a small
repr file with the `repr(out)` so the parent can always read something.
"""

import sys
import json
import traceback
from typing import Any
try:
    try:
    from .logging_bootstrap import get_logger
except ImportError:
    import sys
    import os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    try:
        from core.logging_bootstrap import get_logger
    except ImportError:
        import logging
        def get_logger():
            return logging.getLogger('saiga_child_runner')
except ImportError:
    # Fallback for direct execution
    import sys
    import os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    try:
        from core.logging_bootstrap import get_logger
    except ImportError:
        import logging
        def get_logger():
            return logging.getLogger('saiga_child_runner')

_log = None
try:
    _log = get_logger()
except Exception:
    _log = None  # fallback: keep prints if logger bootstrap fails extremely early


def _safe_generate(model, prompt: str, kwargs: dict) -> Any:
    """Call model.generate with a best-effort signature filter.
    Returns whatever the model returns (generator, object, None).
    """
    try:
        return model.generate(prompt, **kwargs)
    except TypeError:
        # try to filter kwargs by signature
        try:
            import inspect

            sig = inspect.signature(model.generate)
            allowed = set(sig.parameters.keys())
            allowed.discard('self')
            filtered = {k: v for k, v in kwargs.items() if k in allowed}
            return model.generate(prompt, **filtered)
        except Exception:
            try:
                return model.generate(prompt)
            except Exception:
                raise


def _write_repr(out_repr_path: str, out: Any) -> None:
    try:
        r = repr(out)
    except Exception:
        try:
            r = str(out)
        except Exception:
            r = '<UNREPRESENTABLE>'
    try:
        with open(out_repr_path, 'w', encoding='utf-8') as of:
            of.write(r)
    except Exception:
        # best-effort: ignore write failures
        pass


def main() -> int:
    if len(sys.argv) < 4:
        if _log:
            _log.warning('child.usage.error', argc=len(sys.argv))
        else:
            # минимальный UX fallback если логгер не поднялся
            print('USAGE: saiga_child_runner.py <model_path> <input_json> <out_repr_path>')
        return 2

    model_path = sys.argv[1]
    input_json = sys.argv[2]
    out_repr = sys.argv[3]

    try:
        data = json.load(open(input_json, 'r', encoding='utf-8'))
    except Exception as e:
        if _log:
            _log.error('child.input_json.load_fail', error=str(e), path=input_json)
        else:
            try:
                print(f'[CHILD] failed to load input json: {e}', file=sys.stderr)
            except Exception:
                pass
        return 3

    prompt = data.get('prompt', '')
    gen_kwargs = data.get('gen_kwargs', {}) or {}

    try:
        from llama_cpp import Llama
    except Exception as e:
        if _log:
            _log.error('child.import.fail', lib='llama_cpp', error=str(e))
        else:
            try:
                print(f'[CHILD] failed to import llama_cpp: {e}', file=sys.stderr)
            except Exception:
                pass
        _write_repr(out_repr, f'IMPORT_FAIL: {e}')
        return 4

    try:
        # keep defaults small to avoid excessive memory usage from child-runner tests
        model = Llama(model_path=model_path)
        if _log:
            _log.info('child.model.loaded', model_path=model_path)
    except Exception as e:
        if _log:
            _log.error('child.model.load_fail', error=str(e), model_path=model_path)
        else:
            try:
                print(f'[CHILD] failed to load model: {e}', file=sys.stderr)
            except Exception:
                pass
        _write_repr(out_repr, f'MODEL_LOAD_FAIL: {e}')
        return 5

    # Favor options that may increase likelihood of native diagnostics being emitted
    gen_kwargs.setdefault('output_scores', True)
    gen_kwargs.setdefault('return_dict_in_generate', True)

    out = None
    if _log:
        _log.info('child.generate.request', prompt_len=len(prompt), gen_keys=list(gen_kwargs.keys()))
    try:
        out = _safe_generate(model, prompt, gen_kwargs)
    except Exception as e:
        if _log:
            _log.error('child.generate.error', error=str(e), tb=traceback.format_exc()[:3000])
        else:
            try:
                print(f'[CHILD] generate failed: {e}', file=sys.stderr)
                traceback.print_exc()
            except Exception:
                pass

    # Ensure we always write a repr file for the parent
    try:
        _write_repr(out_repr, out)
    except Exception as e:
        if _log:
            _log.warning('child.write_repr.fail', error=str(e), path=out_repr)
        pass

    # If generator/iterator-like, exhaust it and print chunks to stdout
    try:
        if out is not None and hasattr(out, '__iter__') and not isinstance(out, (str, bytes, dict, list, tuple)):
            try:
                for chunk in out:
                    # write chunk representation so parent can see streaming output
                    try:
                        sys.stdout.write(str(chunk))  # оставляем stdout поток для совместимости с внешними инструментами
                        sys.stdout.flush()
                    except Exception:
                        if _log:
                            _log.warning('child.chunk.emit_fail')
                        pass
            except Exception:
                # if iteration itself fails, print repr so parent has a hint
                try:
                    if _log:
                        try:
                            _log.info('child.out.chunk_repr', size=len(repr(out)) if out is not None else 0)
                        except Exception:
                            pass
                    else:
                        try:
                            print('[CHILD-OUT-REPR]', repr(out))
                        except Exception:
                            pass
                except Exception:
                    pass
        else:
            # not iterable: print repr to stdout
            try:
                if _log:
                    _log.info('child.out.repr', size=len(repr(out)) if out is not None else 0)
                else:
                    try:
                        print('[CHILD-OUT-REPR]')
                        print(repr(out))
                    except Exception:
                        pass
            except Exception:
                pass
    except Exception:
        # final fallback: nothing more to do
        pass

    # flush stdout/stderr to help parent capture immediately
    try:
        sys.stdout.flush()
    except Exception:
        pass
    try:
        sys.stderr.flush()
    except Exception:
        pass

    if _log:
        _log.info('child.done')
    return 0


if __name__ == '__main__':
    sys.exit(main())
