import os
import sys
from datetime import datetime, timezone

# ensure project root is on sys.path so `from src.core import ...` works
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
SRC_ROOT = os.path.join(PROJECT_ROOT, 'src')
if SRC_ROOT not in sys.path:
    sys.path.insert(0, SRC_ROOT)
SRC_CORE = os.path.join(SRC_ROOT, 'core')
if SRC_CORE not in sys.path:
    sys.path.insert(0, SRC_CORE)

from src.core.saiga_backend import SaigaBrain
from config import SAIGA_MODEL_PATH

out_path = os.path.join(os.path.dirname(__file__), '..', 'logs', 'saiga_eval_test.txt')
out_path = os.path.abspath(out_path)

model_path = SAIGA_MODEL_PATH or os.path.join(os.path.dirname(__file__), '..', 'data', 'pretrained', 'model-q4_K.gguf')
model_path = os.path.abspath(model_path)

_MODEL_ABSENT = not os.path.exists(model_path)

if _MODEL_ABSENT:
    # Попытка корректного skip в pytest
    try:
        import pytest  # type: ignore
        pytest.skip(f"Saiga model not found at {model_path}", allow_module_level=True)
    except Exception:
        print(f"SKIP: Saiga model not found at {model_path}; test body not executed.")
else:
    try:
        b = SaigaBrain(pretrained_path=model_path)
        text = b.think('Привет, скажи тестовую фразу коротко.')
    except FileNotFoundError:
        try:
            import pytest  # type: ignore
            pytest.skip(f"SaigaBrain could not initialize with model {model_path}", allow_module_level=True)
        except Exception:
            print(f"SKIP: SaigaBrain could not initialize with model {model_path}")
        b = None
        text = None

if not _MODEL_ABSENT and b is not None:
    try:
        with open(out_path, 'a', encoding='utf-8') as f:
            f.write(f"{datetime.now(timezone.utc).isoformat()}\n")
            f.write(f"response={text}\n")
            f.write(f"last_surprise={getattr(b,'last_surprise',None)}\n")
            f.write(f"last_surprise_source={getattr(b,'last_surprise_source',None)}\n")
            f.write(f"last_surprise_reason={getattr(b,'last_surprise_reason',None)}\n")
            f.write(f"last_prefix_match_count={getattr(b,'last_prefix_match_count',None)}\n")
            f.write('\n')
        print('done ->', out_path)
    except Exception as e:  # pragma: no cover
        print(f"WARN: failed to write saiga eval log: {e}")
