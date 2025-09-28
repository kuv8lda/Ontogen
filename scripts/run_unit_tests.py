import unittest
import sys

loader = unittest.TestLoader()
suite = loader.discover('tests', pattern='test_parse_prefix_unittest.py')
runner = unittest.TextTestRunner(verbosity=2)
res = runner.run(suite)
if not res.wasSuccessful():
    sys.exit(1)
