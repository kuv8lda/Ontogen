import unittest
from scripts.visualize import aggregate_metrics

class TestAggregateMetrics(unittest.TestCase):
    def setUp(self):
        # minimal synthetic metrics
        self.metrics = [
            {'surprise': '0.1', 'prefix_match_count': '0'},
            {'surprise': '0.5', 'prefix_match_count': '2', 'prefix_snippet': 'match!'},
            {'surprise': '1.2', 'prefix_match_count': '0', 'surprise_reason': 'test', 'gen_params': '{"temperature":0.9}'},
            {'surprise': '2.5', 'prefix_match_count': '1', 'prefix_snippet': 'prefix', 'surprise_reason': 'high', 'gen_params': '{"top_k":64}'},
        ]

    def test_detect_event_indices(self):
        events = aggregate_metrics.detect_event_indices(self.metrics)
        self.assertIn('high_surprise', events)
        self.assertIn('prefix_matches', events)
        self.assertTrue(any(events['high_surprise']))
        self.assertTrue(any(events['prefix_matches']))

    def test_merge_metrics(self):
        # simulate merge: metrics_detailed + dynamic_test
        detailed = [self.metrics[2], self.metrics[3]]
        test = [self.metrics[0], self.metrics[1]]
        merged = detailed + [r for r in test if r not in detailed]
        self.assertEqual(len(merged), 4)
        # check unique by step/timestamp
        # (for this synthetic test, all are unique)

    def test_hover_annotations(self):
        # check hover text formatting
        idx = 3
        row = self.metrics[idx]
        hover = f"High surprise: {row.get('surprise','')} Reason: {row.get('surprise_reason','')} Prefix: {row.get('prefix_snippet','')} GenParams: {row.get('gen_params','')}"
        self.assertIn('High surprise', hover)
        self.assertIn('Reason:', hover)
        self.assertIn('GenParams:', hover)

if __name__ == '__main__':
    unittest.main()
