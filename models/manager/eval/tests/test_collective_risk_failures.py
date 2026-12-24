import copy
import json
from pathlib import Path
import tempfile
import unittest

from models.manager.eval import collective_risk_failures as audit


class FailureReplay(unittest.TestCase):
    def setUp(self):
        self.reference = [[0, 2, 4, 2, 0, 4], [4, 2, 0, 2, 4, 0]]
        self.base = copy.deepcopy(self.reference)
        self.manager = copy.deepcopy(self.reference)

    def test_one_failure_per_input_even_with_many_wrong_seats(self):
        self.manager[0] = [4, 2, 0, 2, 4, 0]
        stats, flags = audit.paired(self.reference, self.base, self.manager)
        self.assertEqual(flags, [True, False])
        self.assertEqual(stats["inputs"]["manager_only_wrong"], 1)
        self.assertEqual(stats["seats"]["manager_only_wrong"], 4)
        self.assertEqual(stats["same_total_wrong_choices"]["manager"], 1)
        self.assertNotIn("forecasts", json.dumps(stats))

    def test_wrong_same_group_different_seats(self):
        self.base[0][0] = 2
        self.manager[0][3] = 0
        self.manager[1][0] = self.base[1][0] = 0
        stats, _ = audit.paired(self.reference, self.base, self.manager)
        self.assertEqual(stats["inputs"]["both_wrong"], 2)
        self.assertEqual(stats["seats"], dict(both_wrong=1, both_right=9,
                                             manager_only_wrong=1, base_only_wrong=1))

    def test_misalignment_and_invalid_actions(self):
        for bad in ([], self.manager[:1], [[0]*5]*2, [[False]*6]*2, [[1]*6]*2):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                audit.paired(self.reference, self.base, bad)

    def test_unknown_forecasts_cannot_be_marked_real(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root/"manager.json").write_text('{"forecasts":[]}')
            with self.assertRaises(ValueError):
                audit.receipt(root, "manager")

    def test_repeated_history_excluded_even_if_outcomes_differ(self):
        with self.assertRaises(ValueError):
            audit.unique_histories([([[2]*6]*5, target) for target in self.reference])
