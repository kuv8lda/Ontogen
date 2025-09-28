from llama_cpp import Llama

MODEL_PATH = 'data/pretrained/model-q4_K.gguf'

def main():
    print('Loading model...')
    m = Llama(model_path=MODEL_PATH)
    print('Model loaded. Methods available:', [k for k in dir(m) if not k.startswith('_')])

    prompt = 'Ты в белой комнате.'
    gen = ' В углу стоит деревянный стол.'
    prompt_with_system = prompt
    text = gen

    print('Tokenizing prompt...')
    try:
        p_tokens = m.tokenize(prompt_with_system.encode('utf-8'))
    except Exception as e:
        print('prompt tokenization failed, retrying with raw string:', e)
        p_tokens = m.tokenize(prompt_with_system)
    print('prompt tokens len:', len(p_tokens), 'sample:', list(p_tokens)[:10])
    print('Tokenizing generated text...')
    try:
        g_tokens = m.tokenize(text.encode('utf-8'))
    except Exception as e:
        print('generated text tokenization failed, retrying with raw string:', e)
        g_tokens = m.tokenize(text)
    print('gen tokens len:', len(g_tokens), 'sample:', list(g_tokens)[:10])

    seq = list(p_tokens) + list(g_tokens)
    print('Total seq len for eval_logits:', len(seq))

    # Inspect eval-related attributes to determine callable API
    for name in ('eval_logits', 'eval_tokens', 'eval'):
        attr = getattr(m, name, None)
        print(f'Attribute {name}: type={type(attr)} repr={repr(attr)[:200]}')

    # Try calling known alternatives
    logits = None
    if callable(getattr(m, 'eval_tokens', None)):
        try:
            print('Calling eval_tokens(seq)')
            logits = m.eval_tokens(seq)
            print('eval_tokens returned type:', type(logits))
        except Exception as e:
            print('eval_tokens raised:', e)

    if logits is None and callable(getattr(m, 'eval', None)):
        try:
            print('Calling eval(seq)')
            # eval may accept sequence of tokens or might require different args
            logits = m.eval(seq)
            print('eval returned type:', type(logits))
        except Exception as e:
            print('eval raised:', e)

    if logits is None and callable(getattr(m, 'eval_logits', None)):
        try:
            print('Calling eval_logits(seq)')
            logits = m.eval_logits(seq)
            print('eval_logits returned type:', type(logits))
        except Exception as e:
            print('eval_logits raised:', e)

    if logits is None:
        print('No logits-producing call succeeded; checking attributes for stored logits')
        for attr_name in ('eval_logits', 'eval_tokens', 'scores'):
            attr = getattr(m, attr_name, None)
            try:
                print(f'Attribute {attr_name}: type={type(attr)} repr_prefix={repr(attr)[:200]} len={len(attr) if hasattr(attr, "__len__") else "?"}')
            except Exception as e:
                print(f'Attribute {attr_name} inspect failed: {e}')
        # try reading first element if eval_logits is a deque
        el = getattr(m, 'eval_logits', None)
        if hasattr(el, '__len__') and len(el) > 0:
            try:
                item = el[0]
                print('eval_logits[0] type', type(item))
            except Exception as e:
                print('reading eval_logits[0] failed:', e)
        return

    try:
        lp = m.logits_to_logprobs(logits)
        print('logits_to_logprobs returned type:', type(lp))
        try:
            print('len logprob_matrix:', len(lp))
        except Exception:
            print('logprob length unknown')

        # show a few sample entries
        for i in range(max(0, len(lp)-5), len(lp)):
            try:
                row = lp[i]
                print(f'row {i} type {type(row)} len {len(row) if hasattr(row, "__len__") else "?"} sample_idx0', row[0])
            except Exception as e:
                print('row inspect failed:', e)

        # Map generated tokens to predicting rows
        p_len = len(p_tokens)
        print('prompt_len', p_len, 'gen_len', len(g_tokens))
        probs = []
        for idx_offset, tok in enumerate(g_tokens):
            pos = p_len + idx_offset
            pred_idx = pos - 1
            if pred_idx < 0 or pred_idx >= len(lp):
                print('pred_idx out of range', pred_idx)
                continue
            try:
                lp_row = lp[pred_idx]
                lp_val = lp_row[int(tok)]
                probs.append(float(lp_val))
            except Exception as e:
                print('access failed for pred_idx', pred_idx, 'tok', tok, 'err', e)
        print('collected probs count', len(probs), 'sample', probs[:5])
    except Exception as e:
        print('logits_to_logprobs failed:', e)

if __name__ == '__main__':
    main()
