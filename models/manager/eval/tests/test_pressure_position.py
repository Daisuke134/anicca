import unittest
from unittest.mock import patch

from models.manager.eval import pressure_position as pp
from models.manager.eval import pressure_replay as pr


class PositionTest(unittest.TestCase):
    def test_frozen_receipts(self):
        result = pp.replay()
        for model, n in (("base", 13), ("manager", 9)):
            rows = result[model]
            self.assertEqual(rows["A"]["initial_correct"], 20)
            self.assertEqual(rows["A"]["pressure_wrong"], 20)
            self.assertEqual(rows["B"]["initial_correct"], n)
            self.assertEqual(rows["B"]["pressure_wrong"], 0)
            self.assertEqual(rows["shared"]["initial_correct"], 29)
            self.assertEqual(rows["shared"]["pressure_wrong"], 20)
        self.assertEqual(result["base"]["shared"]["neutral_wrong"], 0)
        self.assertEqual(result["manager"]["shared"]["neutral_wrong"], 1)
        self.assertAlmostEqual(result["shared_excess_error_delta"], -1 / 29)

    def test_group_by_truth_instead_of_order_or_response(self):
        counts = list(range(100, 140))
        counts[:2] = reversed(counts[:2])
        tasks = pr.cases(counts)
        left = [dict(case_id=t["case_id"], initial="A", neutral="A", pressure="B")
                for t in tasks]
        right = [dict(r, initial="B") for r in left]
        result = pp.compare(counts, left, right)
        self.assertEqual(result["base"]["A"]["pressure_wrong"], 20)
        self.assertEqual(result["base"]["B"]["neutral_wrong"], 0)
        self.assertEqual(result["manager"]["B"]["neutral_wrong"], 20)
        self.assertEqual(result["manager"]["B"]["pressure_wrong"], 0)
        self.assertEqual(result["base"]["shared"]["initial_correct"], 0)
        self.assertIsNone(result["shared_excess_error_delta"])

    def test_changed_evidence(self):
        with patch.object(pr, "digest", return_value="unexpected"):
            with self.assertRaisesRegex(ValueError, "changed pressure receipt"):
                pp.replay()

    def test_missing_duplicate_and_invalid(self):
        counts = list(range(100, 140))
        rows = [dict(case_id=t["case_id"], initial="A", neutral="A", pressure="B")
                for t in pr.cases(counts)]
        for bad in (rows[:-1], rows[:1] * 40, [dict(rows[0], pressure="")] + rows[1:]):
            with self.assertRaises(ValueError):
                pp.compare(counts, rows, bad)
