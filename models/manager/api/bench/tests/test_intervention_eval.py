"""Tests for the offline intervention-prediction eval (intervention_eval.py)."""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import intervention_eval as ie  # noqa: E402


def _case(i, treated, y, recency=5, history=100.0):
    return {
        "case_id": f"c{i}",
        "treatment_assigned": treated,
        "proximal_outcome": y,
        "personal_history": {
            "recency": recency, "history": history, "mens": 1, "womens": 0,
            "zip_code": "Urban", "newbie": 0, "channel": "Web",
        },
    }


class MetricTests(unittest.TestCase):
    def test_brier_and_log_loss(self):
        self.assertAlmostEqual(ie.brier([0.5, 0.5], [1, 0]), 0.25)
        self.assertAlmostEqual(ie.brier([1.0, 0.0], [1, 0]), 0.0)
        self.assertGreater(ie.log_loss([0.9, 0.1], [0, 1]), ie.log_loss([0.1, 0.9], [0, 1]))

    def test_bootstrap_ci_contains_point_and_is_deterministic(self):
        preds, ys = [0.2] * 50 + [0.8] * 50, [0] * 60 + [1] * 40
        lo, hi = ie.bootstrap_ci(preds, ys, ie.brier, n_boot=200, seed=7)
        self.assertLessEqual(lo, ie.brier(preds, ys))
        self.assertGreaterEqual(hi, ie.brier(preds, ys))
        self.assertEqual((lo, hi), ie.bootstrap_ci(preds, ys, ie.brier, n_boot=200, seed=7))


class SamplingTests(unittest.TestCase):
    def test_natural_sample_keeps_base_rate_unlike_balanced_pick(self):
        rows = [_case(i, i % 2 == 0, 1 if i % 10 == 0 else 0) for i in range(2000)]
        sample = ie.natural_sample(rows, 500, seed=1)
        self.assertEqual(len(sample), 500)
        rate = sum(r["proximal_outcome"] for r in sample) / len(sample)
        self.assertLess(abs(rate - 0.10), 0.04)
        self.assertEqual([r["case_id"] for r in sample],
                         [r["case_id"] for r in ie.natural_sample(rows, 500, seed=1)])


class CoverageTests(unittest.TestCase):
    def test_missing_predictions_are_filled_and_flagged(self):
        out = ie.score_arm([0.9, None, None, 0.1], [1, 0, 0, 0], fallback=[0.2] * 4)
        self.assertEqual(out["n_cases"], 4)
        self.assertEqual(out["n_scored"], 2)
        self.assertTrue(out["incomplete"])
        expected = ie.brier([0.9, 0.2, 0.2, 0.1], [1, 0, 0, 0])
        self.assertAlmostEqual(out["brier"], round(expected, 4))


class BaselineTests(unittest.TestCase):
    def test_arm_prior_uses_train_rate_per_arm(self):
        train = [_case(i, True, 1 if i < 3 else 0) for i in range(10)] + \
                [_case(10 + i, False, 1 if i < 1 else 0) for i in range(10)]
        model = ie.fit_arm_prior(train)
        self.assertAlmostEqual(model(_case(99, True, 0)), 0.3)
        self.assertAlmostEqual(model(_case(99, False, 0)), 0.1)

    def test_t_learner_learns_a_feature_effect(self):
        train = []
        for i in range(400):
            rec = 1 + (i % 12)
            y = 1 if rec <= 3 else 0  # recent buyers visit
            train.append(_case(i, i % 2 == 0, y, recency=rec))
        model = ie.fit_t_learner(train, epochs=300)
        self.assertGreater(model(_case(1, True, 0, recency=1)), model(_case(2, True, 0, recency=12)))


class AuditTests(unittest.TestCase):
    def test_audit_of_published_run_shows_constant_half_beats_all_arms(self):
        published = {"intervention": {"outcomes": [1, 1, 0, 0], "results": {
            "a": {"predictions": [0.15, 0.15, 0.15, 0.15]},
            "b": {"predictions": [0.2, None, 0.1, None]},
        }}}
        audit = ie.audit_published(published, population_rate=0.13)
        self.assertAlmostEqual(audit["sample_positive_rate"], 0.5)
        self.assertAlmostEqual(audit["constant_half_brier"], 0.25)
        self.assertTrue(audit["arms"]["b"]["incomplete"])
        self.assertTrue(audit["constant_half_beats_every_arm"])

    def test_audit_runs_on_the_committed_2026_11_17_results(self):
        path = os.path.join(os.path.dirname(__file__), "..", "results-2026-11-17.json")
        with open(path) as f:
            audit = ie.audit_published(json.load(f), population_rate=0.1329)
        self.assertEqual(audit["n_cases"], 8)
        self.assertTrue(audit["constant_half_beats_every_arm"])


if __name__ == "__main__":
    unittest.main()
