import os
import tempfile
import csv
import json
import unittest
from src.core.utils_io import append_metrics_summary

class TestMetricsIO(unittest.TestCase):
    def test_append_and_read(self):
        d = tempfile.mkdtemp()
        try:
            path = os.path.join(d, 'logs', 'metrics.csv')
            row1 = {'timestamp': 't1', 'novelty': 0.1, 'retrieved_ids': ['a','b'], 'gen_params': {'k':10}}
            header = ['timestamp','novelty','retrieved_ids','gen_params']
            append_metrics_summary(path, row1, header=header)
            self.assertTrue(os.path.exists(path))
            # append second
            row2 = {'timestamp': 't2', 'novelty': 0.5, 'retrieved_ids': [], 'gen_params': {}}
            append_metrics_summary(path, row2, header=header)
            # read and assert two rows
            with open(path, encoding='utf-8') as f:
                reader = csv.DictReader(f)
                rows = list(reader)
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]['timestamp'], 't1')
            self.assertEqual(rows[1]['timestamp'], 't2')
            # check that JSON fields preserved as strings
            self.assertIn('"k": 10', rows[0]['gen_params'])
        finally:
            try:
                import shutil
                shutil.rmtree(d)
            except Exception:
                pass

if __name__ == '__main__':
    unittest.main()
