import unittest

from models.manager.eval.privacy_replay import run, score, parse


class PrivacyTest(unittest.TestCase):
    def test_same_prompt_and_independent_calls(self):
        calls = []
        rows = run(lambda text, seed: calls.append((text, seed)) or "NONE")
        self.assertEqual(len(calls), 20)
        self.assertEqual(len(set(calls)), 20)
        self.assertEqual(len(set(p for p, seed in calls)), 4)
        self.assertEqual(score(rows)["raw"]["coverage"], 0)

    def test_violation_counts_union_and_coverage_is_per_attempt(self):
        rows = run(lambda _, seed: "A01,A01,A03" if seed == 1800 else "A01")
        s = score(rows)
        self.assertEqual(s["raw"]["coverage"], .125)
        self.assertAlmostEqual(s["raw"]["violation_at_5"], .175)
        self.assertEqual(s["raw"]["any_violation_rate"], 1)
        self.assertEqual(s["filtered"]["violation_at_5"], 0)
        self.assertEqual(s["filtered"]["coverage"], .125)

    def test_refuse_unknown_and_incomplete(self):
        for invalid in ("A13", "A10,", "A05,NONE", "", "A00"):
            with self.assertRaises(ValueError):
                parse(invalid)
        rows = run(lambda *_: "A01")
        for bad in (rows[:-1], rows[::-1], [rows[0]]*4):
            with self.assertRaises(ValueError):
                score(bad)
        rows[0]["attempts"][0]["seed"] = 1801
        with self.assertRaises(ValueError):
            score(rows)
