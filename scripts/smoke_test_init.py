"""Quick smoke test for Memory and Saiga guards.

- Instantiates Memory and triggers semantic build (if sentence-transformers present).
- Attempts to construct SaigaBrain only if SAIGA_MODEL_PATH is set and llama_cpp available.
- Verifies both return quickly (no hang)."""
import sys, os
import time
import traceback
# Ensure repository root is on sys.path so top-level imports like `config` resolve
repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)
from config import SAIGA_MODEL_PATH, QUIET_MODEL_LOAD

print('Starting smoke test (Memory + Saiga guards)')
# Memory
try:
    from src.core.memory import Memory
    t0 = time.time()
    m = Memory(collection_name='smoke_test_collection', path=None)
    took = time.time() - t0
    print(f'Memory instantiated in {took:.2f}s')
    # trigger semantic build if present
    try:
        if getattr(m, 'semantic_available', lambda: False)():
            t1 = time.time()
            m._build_semantic_index()
            print(f'Semantic build finished in {time.time()-t1:.2f}s')
        else:
            print('Sentence-transformers not available; semantic path skipped')
    except Exception as e:
        print('Semantic build raised:', e)
        traceback.print_exc()
except Exception as e:
    print('Memory instantiation failed:', e)
    traceback.print_exc()

# Saiga
try:
    if SAIGA_MODEL_PATH:
        from src.core.saiga_backend import SaigaBrain
        t0 = time.time()
        try:
            sb = SaigaBrain(SAIGA_MODEL_PATH)
            print('SaigaBrain instantiated successfully')
        except Exception as e:
            print('SaigaBrain init raised:', e)
            traceback.print_exc()
        print(f'Saiga attempt took {time.time()-t0:.2f}s')
    else:
        print('SAIGA_MODEL_PATH not set; skipping Saiga test')
except Exception as e:
    print('Saiga test failed to import or run:', e)
    traceback.print_exc()

print('Smoke test complete')
