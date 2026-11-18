import unittest
from run_behaviorbench_prior import finite_metrics, denominator, validate_data

class ReceiptTests(unittest.TestCase):
    def test_missing_subtask_cannot_disappear(self):
        from pathlib import Path
        with self.assertRaises(ValueError):
            validate_data([], Path('/tmp/data'), {'files': {'missing.jsonl': 'abc'}})

    def test_failed_parses_are_already_in_total(self):
        self.assertEqual(denominator({'num_samples':500, 'num_valid_predictions':499, 'num_failed_parses':1}), 500)

    def test_undefined_correlation_never_erases_finite_mae(self):
        scores, undefined = finite_metrics({'mae': 2.0, 'correlation': float('nan')})
        self.assertEqual(scores, {'mae':2.0, 'correlation':None})
        self.assertEqual(undefined, ['correlation'])

if __name__ == '__main__': unittest.main()
