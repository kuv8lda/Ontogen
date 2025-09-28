import unittest
import tempfile
from pathlib import Path
from scripts.run_capture_and_merge import parse_prefix_counts_from_log

class ParsePrefixUnittest(unittest.TestCase):
    def write_temp_log(self, content: str) -> Path:
        tf = tempfile.NamedTemporaryFile(delete=False, suffix='.log', mode='w', encoding='utf-8')
        tf.write(content)
        tf.flush()
        tf.close()
        return Path(tf.name)

    def test_single_step_prefix(self):
        content = """
--- STEP 1 ---
Some init logs
Llama.generate: 159 prefix-match hit, remaining 42 prompt tokens to eval
Other stuff
"""
        p = self.write_temp_log(content)
        counts = parse_prefix_counts_from_log(p)
        self.assertEqual(counts.get(1), 159)

    def test_multiple_prefixes_and_steps(self):
        content = """
--- STEP 2 ---
Llama.generate: 10 prefix-match
Llama.generate: 5 prefix-match
--- STEP 3 ---
Noise
prefix-match 3
"""
        p = self.write_temp_log(content)
        counts = parse_prefix_counts_from_log(p)
        self.assertEqual(counts.get(2), 15)
        self.assertEqual(counts.get(3), 3)

    def test_no_step_marker_maps_to_minus1(self):
        content = """
Startup
Llama.generate: 7 prefix-match
Other
"""
        p = self.write_temp_log(content)
        counts = parse_prefix_counts_from_log(p)
        self.assertEqual(counts.get(-1), 7)

if __name__ == '__main__':
    unittest.main()
