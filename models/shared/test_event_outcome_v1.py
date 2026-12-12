"""Unit tests for event-outcome-v1 and the society cohort adapter."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from event_outcome_v1 import validate_event_record, validate_cohort_result
from society_cohort_adapter import society_output_to_cohort

ENGINE_FIXTURE = {"steps": 48, "baseline_mean_adoption": 0.11,
                  "treatment_mean_adoption": 0.19, "uplift_mean": 0.08,
                  "info_only_uplift": 0.02, "exposure_only_uplift": 0.01}


def base_event():
    return {"schema_version": "event-outcome-v1", "record_kind": "observation",
            "surface": "managerbench", "subject_id": "hillstrom-23441",
            "decision": {"delivery_id": "dlv_1", "intervention_id": None,
                         "arm": "control", "assigned_probability": 0.5,
                         "decided_at": "2008-01-01T00:00:00Z"},
            "outcome": {"outcome_name": "visit", "proximal_outcome": 0,
                        "outcome_window_sec": 1209600, "outcome_observed": True}}


class TestEventRecord(unittest.TestCase):
    def test_control_delivery_valid(self):
        self.assertEqual(validate_event_record(base_event()), [])

    def test_null_record_kind_rejected(self):
        r = base_event(); r["record_kind"] = None
        self.assertTrue(validate_event_record(r))

    def test_null_intervention_means_control_only(self):
        r = base_event(); r["decision"]["arm"] = "treatment"
        self.assertTrue(validate_event_record(r))

    def test_deterministic_policy_rejected(self):
        r = base_event(); r["decision"]["assigned_probability"] = 1.0
        self.assertTrue(validate_event_record(r))


class TestCohortAdapter(unittest.TestCase):
    def test_fixture_converts(self):
        rec, dropped = society_output_to_cohort(
            ENGINE_FIXTURE, scenario_id="soc-accept-01", n_subjects=8,
            horizon="48-steps-unmapped", release_sha="b9ced169e152d296caa1d88641ab93834d4af3c5")
        self.assertEqual(dropped, [])
        self.assertEqual(rec["record_kind"], "simulation")
        self.assertEqual(rec["metrics"]["uplift_mean"], 0.08)
        self.assertEqual(validate_cohort_result(rec), [])

    def test_missing_horizon_raises_no_zero_fill(self):
        with self.assertRaises(ValueError):
            society_output_to_cohort(ENGINE_FIXTURE, scenario_id="s", n_subjects=8, horizon=None)

    def test_missing_engine_metric_stays_null(self):
        rec, _ = society_output_to_cohort({"steps": 6}, scenario_id="s", n_subjects=2,
                                          horizon="6-steps-unmapped")
        self.assertIsNone(rec["metrics"]["uplift_mean"])

    def test_aggregate_never_carries_case_fields(self):
        rec, _ = society_output_to_cohort(ENGINE_FIXTURE, scenario_id="s", n_subjects=2,
                                          horizon="h")
        rec["case_id"] = "x"
        self.assertTrue(any("case_id" in p for p in validate_cohort_result(rec)))


if __name__ == "__main__":
    unittest.main()
