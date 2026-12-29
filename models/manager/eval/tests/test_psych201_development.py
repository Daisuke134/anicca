"""Tiny artificial cases only. No internet or reference model required."""
import math
import unittest

from models.manager.eval import psych201_development as dev


class PublicHistory(unittest.TestCase):
    def test_holdout_is_family_wide(self):
        self.assertEqual(dev.study(" Demo2021variant/task "), "demo2021")
        self.assertEqual(dev.study("DEMO2021b"), "demo2021")
        self.assertNotEqual(dev.study("DEMO2020"), dev.study("demo2021"))

    def test_inputs_have_the_same_identity_across_different_answers(self):
        self.assertEqual(dev.identity("a <<yes>>  b"), dev.identity("A << no >> b"))
        self.assertNotEqual(dev.identity("a <<yes>> b"), dev.identity("a <<yes>> c"))

    def test_reveal_after_scoring_each_token(self):
        ids = [3, 3, 2, 3, 3]
        mask = [False, True, False, True, True]
        # Third choice: context 3 of 4; both previous choices are 3.
        probs = list(dev.probabilities(ids, mask, vocab_size=4))
        self.assertEqual(probs[:2], [(.625, .625), (.78125, .78125)])
        self.assertAlmostEqual(probs[2][0], .825)
        self.assertAlmostEqual(probs[2][1], (2 + .65) / 3)
        self.assertEqual(list(dev.probabilities(ids[:2], mask[:2], 4)), probs[:1])
        self.assertTrue(all(math.isfinite(-math.log(p)) for pair in probs for p in pair))

    def test_no_fabricated_input(self):
        with self.assertRaises(ValueError):
            list(dev.probabilities([0, 1], [True]))
        with self.assertRaises(ValueError):
            list(dev.probabilities([3, 4], [True, True], 4))

    def test_partial_sample_cannot_report_a_full_comparison(self):
        with self.assertRaisesRegex(ValueError, "incomplete"):
            dev.score(None, [["x"]], 0)
