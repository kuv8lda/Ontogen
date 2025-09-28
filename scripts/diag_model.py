import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRETRAINED = ROOT / 'data' / 'pretrained'

print('ROOT:', ROOT)
print('PRETRAINED folder exists:', PRETRAINED.exists())
if PRETRAINED.exists():
    print('Files in data/pretrained:')
    for p in sorted(PRETRAINED.iterdir()):
        print(' -', p.name)

try:
    import transformers
    import torch
    print('transformers version:', transformers.__version__)
    print('torch version:', torch.__version__)
except Exception as e:
    print('Cannot import transformers/torch:', e)
    sys.exit(1)

from transformers import AutoTokenizer, AutoModelForCausalLM

# Try loading tokenizer + model from data/pretrained

def try_load(path):
    try:
        print('\nLoading tokenizer from', path)
        tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
        print('Tokenizer loaded. vocab_size=', getattr(tokenizer, 'vocab_size', 'unknown'))
    except Exception as e:
        print('Tokenizer load failed:', e)
        tokenizer = None
    try:
        print('\nLoading model from', path)
        model = AutoModelForCausalLM.from_pretrained(path, local_files_only=True)
        model.eval()
        print('Model loaded. config:', model.config.__dict__.keys())
    except Exception as e:
        print('Model load failed:', e)
        model = None
    return tokenizer, model

tokenizer, model = try_load(str(PRETRAINED))
if not tokenizer or not model:
    print('\nFailed to load tokenizer or model from local folder. Exiting diagnostics.')
    sys.exit(1)

# Encode/decode test
samples = [
    'Привет, мир!',
    'Ты в белой комнате с мягким светом. В углу стоит деревянный стол, на полу лежит мягкий ковёр.'
]
for s in samples:
    print('\n--- Encode/Decode test ---')
    print('orig:', s)
    ids = tokenizer.encode(s)
    print('ids len:', len(ids), 'ids sample:', ids[:20])
    dec = tokenizer.decode(ids, skip_special_tokens=True)
    print('decoded:', dec)
    if dec != s:
        print('NOTE: decoded != orig (possible tokenizer mismatch or normalization)')

# Token-level inspect of a simple prompt
prompt = samples[-1]
enc = tokenizer(prompt, return_tensors='pt')
print('\nPrompt token ids length:', enc['input_ids'].shape)
print('input_ids sample:', enc['input_ids'][0][:50])

# Generation tests
print('\n--- Generation: sampling (temp=0.7) ---')
with torch.no_grad():
    out = model.generate(**enc, max_new_tokens=50, do_sample=True, temperature=0.7, top_p=0.9)
    text = tokenizer.decode(out[0], skip_special_tokens=True)
    print('sampling output:\n', text)

print('\n--- Generation: greedy/beam (num_beams=3) ---')
with torch.no_grad():
    out2 = model.generate(**enc, max_new_tokens=50, do_sample=False, num_beams=3)
    text2 = tokenizer.decode(out2[0], skip_special_tokens=True)
    print('beam output:\n', text2)

print('\nDiagnostics complete.')
