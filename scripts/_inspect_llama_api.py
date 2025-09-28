import inspect
from llama_cpp import Llama
print('create_completion sig:', inspect.signature(Llama.create_completion))
print('create_chat_completion sig:', inspect.signature(Llama.create_chat_completion))
print('sample sig:', inspect.signature(Llama.sample))
print('eval_logits sig:', inspect.signature(Llama.eval_logits))
print('logits_to_logprobs sig:', inspect.signature(Llama.logits_to_logprobs))
