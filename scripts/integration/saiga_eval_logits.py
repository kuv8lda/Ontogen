"""Integration (slow) Saiga evaluation script.

Moved from scripts/test_saiga_eval_logits.py to avoid automatic pytest collection.
Run manually:
    python scripts/integration/saiga_eval_logits.py
Optional env:
    ONTOGEN_SAIGA_QUIET=1   -> suppress verbose model metadata if quiet mode supported.
"""
import os, sys
from datetime import datetime, timezone

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.core.saiga_backend import SaigaBrain  # type: ignore
from config import SAIGA_MODEL_PATH

out_path = os.path.join(PROJECT_ROOT, 'logs', 'saiga_eval_test.txt')
model_path = SAIGA_MODEL_PATH or os.path.join(PROJECT_ROOT, 'data', 'pretrained', 'model-q4_K.gguf')

brain = SaigaBrain(pretrained_path=model_path)
resp = brain.think('Привет, скажи тестовую фразу коротко.')

os.makedirs(os.path.dirname(out_path), exist_ok=True)
with open(out_path, 'a', encoding='utf-8') as f:
    f.write(f"{datetime.now(timezone.utc).isoformat()}\n")
    f.write(f"response={resp}\n")
    f.write(f"last_surprise={brain.last_surprise}\n")
    f.write(f"last_surprise_source={brain.last_surprise_source}\n")
    f.write(f"last_surprise_reason={brain.last_surprise_reason}\n")
    f.write(f"last_prefix_match_count={getattr(brain, 'last_prefix_match_count', None)}\n")
    f.write('\n')

print('Done. Log written to', out_path)
