import unittest

from ingest_intervention_cases import ingest, record_problems

COMPLETE = {
    "person_id": "user-0001",
    "decision_point_at": "2026-11-25T09:00:00+09:00",
    "available": True,
    "personal_history": {"opens_7d": 3},
    "treatment_assigned": True,
    "assigned_probability": 0.5,
    "intervention_id": "int-0001",
    "delivery_id": "del-0001",
    "proximal_outcome": 1,
    "outcome_window_sec": 3600,
    "outcome_observed": True,
}


class IngestTests(unittest.TestCase):
    def test_complete_record_becomes_case_with_derived_id(self):
        cases, blocked = ingest([COMPLETE])
        self.assertEqual(blocked, [])
        self.assertEqual(len(cases), 1)
        self.assertEqual(cases[0]["case_id"], "case-int-0001")

    def test_missing_probability_is_blocked_not_invented(self):
        rec = {k: v for k, v in COMPLETE.items() if k != "assigned_probability"}
        cases, blocked = ingest([rec])
        self.assertEqual(cases, [])
        self.assertEqual(len(blocked), 1)
        self.assertIn("missing: assigned_probability", blocked[0]["reasons"])

    def test_probability_one_is_invalid(self):
        rec = dict(COMPLETE, assigned_probability=1.0)
        self.assertTrue(any("assigned_probability" in r for r in record_problems(rec)))

    def test_treated_without_delivery_id_is_blocked(self):
        rec = {k: v for k, v in COMPLETE.items() if k != "delivery_id"}
        cases, blocked = ingest([rec])
        self.assertEqual(cases, [])
        self.assertTrue(any("delivery_id" in r for r in blocked[0]["reasons"]))

    def test_control_record_needs_no_delivery_id(self):
        rec = dict(COMPLETE, treatment_assigned=False)
        rec.pop("intervention_id")
        rec.pop("delivery_id")
        rec["case_id"] = "case-ctl-1"
        cases, blocked = ingest([rec])
        self.assertEqual(blocked, [])
        self.assertEqual(len(cases), 1)

    def test_cases_sorted_by_decision_point(self):
        later = dict(COMPLETE, intervention_id="int-0002",
                     decision_point_at="2026-11-25T10:00:00+09:00")
        cases, _ = ingest([later, COMPLETE])
        self.assertEqual([c["intervention_id"] for c in cases], ["int-0001", "int-0002"])


if __name__ == "__main__":
    unittest.main()
