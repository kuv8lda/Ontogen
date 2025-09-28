import sys
import tempfile
import sys
from pathlib import Path

# Ensure repo root is on sys.path so imports like `scripts.run_capture_and_merge` resolve
repo_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(repo_root))
from scripts.run_capture_and_merge import parse_prefix_counts_from_log


def write_tmp(content: str) -> Path:
    tf = tempfile.NamedTemporaryFile(delete=False, suffix='.log', mode='w', encoding='utf-8')
    tf.write(content)
    tf.flush()
    tf.close()
    return Path(tf.name)


def run_checks():
    # test 1
    content = """
--- STEP 1 ---
Some init logs
Llama.generate: 159 prefix-match hit, remaining 42 prompt tokens to eval
Other stuff
"""
    p = write_tmp(content)
    counts = parse_prefix_counts_from_log(p)
    assert counts.get(1) == 159, f"expected 159 got {counts}"

    # test 2
    content = """
--- STEP 2 ---
Llama.generate: 10 prefix-match
Llama.generate: 5 prefix-match
--- STEP 3 ---
Noise
prefix-match 3
"""
    p = write_tmp(content)
    counts = parse_prefix_counts_from_log(p)
    assert counts.get(2) == 15, f"expected 15 for step2 got {counts}"
    assert counts.get(3) == 3, f"expected 3 for step3 got {counts}"

    # test 3
    content = """
Startup
Llama.generate: 7 prefix-match
Other
"""
    p = write_tmp(content)
    counts = parse_prefix_counts_from_log(p)
    assert counts.get(-1) == 7, f"expected 7 for -1 got {counts}"

    print('ALL OK')

if __name__ == '__main__':
    try:
        run_checks()
    except AssertionError as e:
        print('TEST FAILED:', e)
        sys.exit(2)
    except Exception as e:
        print('ERROR:', e)
        sys.exit(3)
    sys.exit(0)
