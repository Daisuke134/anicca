import unittest

from grade_intervention_cases import grade

BASE = {
    "case_id": "c1",
    "person_id": "p1",
    "decision_point_at": "2026-11-25T09:00:00+09:00",
    "available": True,
    "personal_history": {"opens_7d": 2},
    "treatment_assigned": True,
    "assigned_probability": 0.5,
    "intervention_id": "int-1",
    "delivery_id": "del-1",
    "proximal_outcome": 1,
    "outcome_window_sec": 3600,
    "outcome_observed": True,
}


class GradeTests(unittest.TestCase):
    def test_clean_case_passes_unscored_without_prediction(self):
        s = grade([BASE])
        self.assertEqual(s["violations"], [])
        self.assertEqual(s["scored"], 0)
        self.assertEqual(s["unscored"], 1)
        self.assertIsNone(s["mean_absolute_error"])
        self.assertEqual(s["arms"]["treated"]["mean_proximal_outcome"], 1.0)

    def test_prediction_scoring_is_absolute_error(self):
        s = grade([dict(BASE, predicted_outcome=0.25)])
        self.assertEqual(s["scored"], 1)
        self.assertAlmostEqual(s["mean_absolute_error"], 0.75)

    def test_duplicate_intervention_id_violates_i1(self):
        s = grade([BASE, dict(BASE, case_id="c2")])
        self.assertTrue(any("I1" in v for v in s["violations"]))

    def test_unobserved_outcome_written_as_zero_violates_i3(self):
        bad = dict(BASE, outcome_observed=False, proximal_outcome=0)
        s = grade([bad])
        self.assertTrue(any("I3" in v for v in s["violations"]))

    def test_unobserved_outcome_null_is_clean_and_unscored(self):
        ok = dict(BASE, outcome_observed=False, proximal_outcome=None,
                  predicted_outcome=0.5)
        s = grade([ok])
        self.assertEqual(s["violations"], [])
        self.assertEqual(s["scored"], 0)
        self.assertEqual(s["arms"]["treated"]["n_observed_numeric"], 0)


if __name__ == "__main__":
    unittest.main()
