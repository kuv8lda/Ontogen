from pathlib import Path
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM

ROOT = Path(__file__).resolve().parent.parent
PRETRAINED = ROOT / 'data' / 'pretrained'

tokenizer = AutoTokenizer.from_pretrained(str(PRETRAINED), local_files_only=True)
model = AutoModelForCausalLM.from_pretrained(str(PRETRAINED), local_files_only=True)
model.eval()

prompt = 'Ты в белой комнате с мягким светом. В углу стоит деревянный стол, на полу лежит мягкий ковёр.'
enc = tokenizer(prompt, return_tensors='pt')

configs = [
    ('greedy', dict(do_sample=False, num_beams=1, temperature=0.0, max_new_tokens=30, no_repeat_ngram_size=3, repetition_penalty=1.0)),
    ('beam3', dict(do_sample=False, num_beams=3, temperature=0.0, max_new_tokens=30, no_repeat_ngram_size=3, repetition_penalty=1.0)),
    ('conservative_sample', dict(do_sample=True, temperature=0.2, top_p=0.9, top_k=40, max_new_tokens=30, no_repeat_ngram_size=3, repetition_penalty=1.3)),
    ('high_rep_penalty', dict(do_sample=True, temperature=0.5, top_p=0.95, max_new_tokens=30, no_repeat_ngram_size=3, repetition_penalty=1.6)),
]

for name, params in configs:
    print('\n---', name, '---')
    with torch.no_grad():
        out = model.generate(**enc, pad_token_id=tokenizer.eos_token_id, eos_token_id=tokenizer.eos_token_id, **params)
    text = tokenizer.decode(out[0], skip_special_tokens=True)
    # strip prompt
    if text.startswith(prompt):
        resp = text[len(prompt):].strip()
    else:
        resp = text
    print(resp)

print('\nDone')
