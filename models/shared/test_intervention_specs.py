"""Fixture-only verification for the intervention measurement specs."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from intervention_specs import (SPECS, OUTCOME_APP_OPEN, cohort_guard,
                                fixture_events)
from event_outcome_v1 import validate_event_record


class TestFixturesValidate(unittest.TestCase):
    def test_all_specs_fixtures_pass_v1(self):
        for key in SPECS:
            events = fixture_events(key)
            self.assertEqual(len(events), 3)
            for ev in events:
                self.assertEqual(validate_event_record(ev), [], key)

    def test_control_delivery_carries_null_intervention(self):
        control = fixture_events("self_monitoring")[1]
        self.assertEqual(control["decision"]["arm"], "control")
        self.assertIsNone(control["decision"]["intervention_id"])

    def test_unobserved_stays_unobserved(self):
        unobserved = fixture_events("self_monitoring")[2]
        self.assertFalse(unobserved["outcome"]["outcome_observed"])


class TestCohortGuard(unittest.TestCase):
    def test_arms_observed_zero_and_missing_are_separate(self):
        for key in SPECS:
            arms = cohort_guard(key, fixture_events(key))["by_arm"]
            self.assertEqual(arms["treatment"]["first_response"],
                             dict(success=1, observed_no_success=0, unobserved=1, no_opportunity=0))
            self.assertEqual(arms["control"]["first_response"],
                             dict(success=0, observed_no_success=1, unobserved=0, no_opportunity=0))

    def test_late_outcome_is_unobserved(self):
        events = fixture_events("self_monitoring")
        events[0]["outcome"]["observed_at"] = "2026-12-13T09:00:01Z"
        result = cohort_guard("self_monitoring", events)["by_arm"]["treatment"]["first_response"]
        self.assertEqual((result["success"], result["unobserved"]), (0, 2))

    def test_duplicate_delivery_and_nonbinary_outcome_rejected(self):
        events = fixture_events("self_monitoring")
        with self.assertRaises(ValueError):
            cohort_guard("self_monitoring", events + events[:1])
        events[0]["outcome"]["proximal_outcome"] = 7
        with self.assertRaises(ValueError):
            cohort_guard("self_monitoring", events)

    def test_no_cue_does_not_mean_intention_failed(self):
        events = fixture_events("implementation_intention")
        events[0]["outcome"].update(cue_observed=False, proximal_outcome=None)
        result = cohort_guard("implementation_intention", events)["by_arm"]["treatment"]["first_response"]
        self.assertEqual(result, dict(success=0, observed_no_success=0, unobserved=1, no_opportunity=1))

    def test_non_fixture_observations_refused(self):
        events = fixture_events("self_monitoring")
        events[0]["record_kind"] = "observation"
        with self.assertRaises(ValueError):
            cohort_guard("self_monitoring", events)

    def test_app_open_rejected_as_success(self):
        events = fixture_events("self_monitoring")
        events[0]["outcome"]["outcome_name"] = OUTCOME_APP_OPEN
        with self.assertRaises(ValueError):
            cohort_guard("self_monitoring", events)

    def test_sustained_counted_separately(self):
        events = fixture_events("weekly_goal")
        events[0]["outcome"]["outcome_name"] = SPECS["weekly_goal"].sustained_outcome
        events[0]["outcome"].update(
            outcome_window_sec=SPECS["weekly_goal"].sustained_window_sec,
            observed_at="2027-01-09T09:00:00Z",
        )
        treatment = cohort_guard("weekly_goal", events)["by_arm"]["treatment"]
        self.assertEqual(treatment["first_response"]["success"], 0)
        self.assertEqual(treatment["sustained"]["success"], 1)


if __name__ == "__main__":
    unittest.main()
