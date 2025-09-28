import os
import tempfile
import shutil
import unittest
import json


class TestLoggingPortSmoke(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.old = os.getcwd()
        os.chdir(self.tmp)
        os.makedirs('logs', exist_ok=True)
        # Ensure file adapter enabled, console disabled for cleaner output
        os.environ['ONT_LOG_DISABLE_CONSOLE'] = '1'
        os.environ['ONT_LOG_DISABLE_FILE'] = '0'
        # Disable legacy CSV to isolate structured logging
        os.environ['ONT_DISABLE_LEGACY_CSV_METRICS'] = '1'

    def tearDown(self):
        os.chdir(self.old)
        shutil.rmtree(self.tmp, ignore_errors=True)
        for k in ['ONT_LOG_DISABLE_CONSOLE','ONT_LOG_DISABLE_FILE','ONT_DISABLE_LEGACY_CSV_METRICS']:
            os.environ.pop(k, None)

    def test_basic_metric_and_dynamics(self):
        from src.core.logging_bootstrap import get_logger
        log = get_logger()
        # Emit a couple of metric rows
        log.log_metric_row({'event': 'metric.test', 'value': 1})
        log.log_metric_row({'event': 'metric.test', 'value': 2})
        # Emit dynamics row
        log.log_dynamics_row({'event': 'dynamics.test', 'state_before': {'a':1}, 'state_after': {'a':2}})
        # Emit info
        log.info('info.event', detail='ok')
        # Flush by re-instantiating (same singleton) then read file
        events_path = os.path.join('logs', 'events.log')
        self.assertTrue(os.path.exists(events_path), 'events.log should exist')
        with open(events_path, 'r', encoding='utf-8') as f:
            lines = [l.strip() for l in f if l.strip()]
        # At least 4 lines (2 metric + 1 dynamics + 1 info)
        self.assertGreaterEqual(len(lines), 4)
        # Parse and check types distribution
        parsed = [json.loads(l) for l in lines]
        types = {p.get('type') or p.get('level') for p in parsed}
        self.assertIn('metric', types)
        self.assertIn('dynamics', types)
        # Ensure our custom fields preserved
        any_metric = [p for p in parsed if p.get('type') == 'metric' and p.get('event') == 'metric.test']
        self.assertTrue(any_metric)


if __name__ == '__main__':
    unittest.main()
