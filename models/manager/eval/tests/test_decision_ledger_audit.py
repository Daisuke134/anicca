import unittest

from models.manager.eval.decision_ledger_audit import audit_decision_ledger


def _make_decision(idx: int, **overrides):
    base = {
        "decision_id": f"dec-{idx:04d}",
        "consented": True,
        "is_synthetic": False,
        "timestamp": "2026-12-17T03:10:00Z",
        "context": {"surface": "anicca_aside", "locale": "ja"},
        "candidates": ["nudge_short", "pass"],
        "propensity": 0.65,
        "prediction": {"helpfulness": 0.72},
        "uncertainty": 0.14,
        "execution_status": "delivered",
        "selected_action": "nudge_short",
        "outcome": {"accepted": True},
    }
    base.update(overrides)
    return base


class DecisionLedgerAuditTests(unittest.TestCase):
    def test_separates_intentional_silence_from_unobserved_outcome(self):
        records = [
            _make_decision(1, selected_action="pass", execution_status="pass", outcome={"felt_respected": True}),
            _make_decision(2, selected_action="pass", execution_status="pass", outcome=None),
            _make_decision(3, selected_action="nudge_short", execution_status="delivered", outcome=None),
            _make_decision(4, selected_action="nudge_short", execution_status="delivered", outcome={"accepted": False}),
        ]
        report = audit_decision_ledger(records)
        self.assertTrue(report.schema_clean)
        self.assertEqual(report.unique_consented_real_decisions, 4)
        self.assertEqual(report.intentional_silence_count, 2)
        self.assertEqual(report.intervention_count, 2)
        self.assertEqual(report.observed_outcome_count, 2)
        self.assertEqual(report.unobserved_outcome_count, 2)
        self.assertEqual(report.intentional_silence_observed_count, 1)
        self.assertEqual(report.intentional_silence_unobserved_count, 1)

    def test_rejects_synthetic_unconsented_duplicates_and_bad_propensity(self):
        records = [
            _make_decision(1),
            _make_decision(1),  # duplicate id
            _make_decision(2, is_synthetic=True),
            _make_decision(3, consented=False),
            _make_decision(4, propensity=0.0),  # invalid: must be in (0, 1]
            _make_decision(5, propensity=1.2),  # invalid
            _make_decision(6, context={}),  # incomplete schema
        ]
        report = audit_decision_ledger(records)
        self.assertFalse(report.schema_clean)
        self.assertEqual(report.unique_consented_real_decisions, 1)
        self.assertEqual(report.duplicate_decision_id_count, 1)
        self.assertEqual(report.synthetic_rejected_count, 1)
        self.assertEqual(report.unconsented_count, 1)
        self.assertEqual(report.invalid_propensity_count, 2)
        self.assertEqual(report.incomplete_schema_count, 1)

    def test_milestone_progression_50_to_100(self):
        records = [_make_decision(i) for i in range(55)]
        report = audit_decision_ledger(records)
        self.assertTrue(report.schema_clean)
        self.assertEqual(report.current_milestone_reached, 50)
        self.assertEqual(report.next_milestone, 100)
        self.assertEqual(report.remaining_to_next_milestone, 45)


if __name__ == "__main__":
    unittest.main()
