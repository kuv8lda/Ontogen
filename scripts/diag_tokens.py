from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parent.parent
PRETRAINED = ROOT / 'data' / 'pretrained'

from transformers import AutoTokenizer, AutoModelForCausalLM
import torch

print('Loading tokenizer and model...')
tokenizer = AutoTokenizer.from_pretrained(str(PRETRAINED), local_files_only=True)
model = AutoModelForCausalLM.from_pretrained(str(PRETRAINED), local_files_only=True)
model.eval()

print('tokenizer.vocab_size =', getattr(tokenizer, 'vocab_size', None))
print('model.config.vocab_size =', getattr(model.config, 'vocab_size', None))

prompt = 'Ты в белой комнате с мягким светом. В углу стоит деревянный стол, на полу лежит мягкий ковёр.'
enc = tokenizer(prompt, return_tensors='pt')
with torch.no_grad():
    out = model.generate(**enc, max_new_tokens=30, do_sample=True, temperature=0.7, top_p=0.9)

ids = out[0].tolist()
print('\nGenerated ids (len={}):'.format(len(ids)))
print(ids[:200])

tokens = tokenizer.convert_ids_to_tokens(ids)
print('\nFirst tokens:')
print(tokens[:200])

# Show per-token decoded pieces (one-token decode)
print('\nPer-token decoded pieces (first 100):')
for i, tid in enumerate(ids[:100]):
    piece = tokenizer.decode([tid], skip_special_tokens=True)
    print(i, tid, repr(piece))

print('\nFull decoded text:')
print(tokenizer.decode(ids, skip_special_tokens=True))
