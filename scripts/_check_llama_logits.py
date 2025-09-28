from llama_cpp import Llama
import sys
model_path = r'C:\Users\Kirill\Desktop\Ontogen\data\pretrained\model-q4_K.gguf'
print('Loading model (may take seconds)...')
l = Llama(model_path=model_path, n_ctx=2048)
print('Model loaded. n_ctx=', l.n_ctx)
prompt = 'Привет, как дела?'
tokens = l.tokenize(prompt)
print('tokenized prompt len=', len(tokens))
try:
    res = l.create_completion(prompt=prompt, max_tokens=8, temperature=0.2)
    print('create_completion returned keys:', list(res.keys()) if isinstance(res, dict) else type(res))
except Exception as e:
    print('create_completion failed:', e)
try:
    logits = l.eval_logits(tokens)
    print('eval_logits returned type:', type(logits))
    lp = l.logits_to_logprobs(logits)
    print('logits_to_logprobs sample len:', len(lp) if hasattr(lp, '__len__') else 'unknown')
except Exception as e:
    print('eval_logits/logits_to_logprobs failed:', e)
