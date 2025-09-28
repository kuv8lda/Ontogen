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

b = SaigaBrain(pretrained_path=model_path)
text = b.think('Привет, скажи тестовую фразу коротко.')

with open(out_path, 'a', encoding='utf-8') as f:
    f.write(f"{datetime.now(timezone.utc).isoformat()}\n")
    f.write(f"response={text}\n")
    f.write(f"last_surprise={b.last_surprise}\n")
    f.write(f"last_surprise_source={b.last_surprise_source}\n")
    f.write(f"last_surprise_reason={b.last_surprise_reason}\n")
    f.write(f"last_prefix_match_count={b.last_prefix_match_count}\n")
    f.write('\n')

print('done ->', out_path)
