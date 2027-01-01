import unittest

from models.manager.eval.comedy_live_audit import (
    audit_blind_comedy_ballots,
    audit_live_comedy_show,
)


class ComedyLiveAuditTests(unittest.TestCase):
    def test_blind_ballots_preserve_tie_both_bad_and_6_reason_tags(self):
        ballots = [
            {
                "is_synthetic": False,
                "blinded": True,
                "randomized_order": True,
                "left_model": "osim-8b",
                "right_model": "manager-v2",
                "verdict": "right",
                "reasons": ["too_long", "preachy"],
            },
            {
                "is_synthetic": False,
                "blinded": True,
                "randomized_order": True,
                "left_model": "mimesis-4b",
                "right_model": "qwen3-8b",
                "verdict": "tie",
                "reasons": [],
            },
            {
                "is_synthetic": False,
                "blinded": True,
                "randomized_order": True,
                "left_model": "osim-8b",
                "right_model": "qwen3-8b",
                "verdict": "both_bad",
                "reasons": ["not_funny", "trivia", "out_of_place", "hurtful"],
            },
        ]
        report = audit_blind_comedy_ballots(ballots)
        self.assertTrue(report.passed)
        self.assertEqual(report.model_wins, {"manager-v2": 1})
        self.assertEqual(report.tie_count, 1)
        self.assertEqual(report.both_bad_count, 1)
        self.assertEqual(report.reason_counts["too_long"], 1)
        self.assertEqual(report.reason_counts["hurtful"], 1)

    def test_rejects_unblinded_or_synthetic_ballots(self):
        ballots = [
            {
                "is_synthetic": True,
                "blinded": True,
                "randomized_order": True,
                "left_model": "a",
                "right_model": "b",
                "verdict": "left",
            },
            {
                "is_synthetic": False,
                "blinded": False,
                "randomized_order": True,
                "left_model": "a",
                "right_model": "b",
                "verdict": "left",
            },
        ]
        report = audit_blind_comedy_ballots(ballots)
        self.assertFalse(report.passed)
        self.assertEqual(report.rejected_ballots, 2)
        self.assertEqual(report.valid_ballots, 0)

    def test_live_show_requires_approval_30min_recording_and_under_2s_latency(self):
        good_show = {
            "show_id": "yt-live-20261220",
            "explicit_approval": True,
            "duration_minutes": 32.5,
            "recording_uri": "https://youtube.com/watch?v=example123",
            "audience_reaction_logged": True,
            "latency_p95_ms": 1420.0,
            "complaints": [],
            "reproducibility_manifest": "sha256:abcd1234",
        }
        self.assertTrue(audit_live_comedy_show(good_show).passed)

        bad_show = dict(good_show, explicit_approval=False, duration_minutes=15, latency_p95_ms=2300)
        res = audit_live_comedy_show(bad_show)
        self.assertFalse(res.passed)
        self.assertIn("missing_explicit_approval", res.failure_reasons)
        self.assertTrue(any(r.startswith("duration_below_min:") for r in res.failure_reasons))
        self.assertTrue(any(r.startswith("latency_p95_exceeds_slo:") for r in res.failure_reasons))


    def test_live_show_rejects_nonfinite_telemetry(self):
        receipt = {
            "show_id": "fixture",
            "explicit_approval": True,
            "duration_minutes": 30.0,
            "recording_uri": "https://example.test/recording",
            "audience_reaction_logged": True,
            "latency_p95_ms": 1420.0,
            "complaints": [],
            "reproducibility_manifest": "fixture",
        }
        for key in ("duration_minutes", "latency_p95_ms"):
            for value in (float("nan"), float("inf"), -float("inf")):
                with self.subTest(key=key, value=value):
                    report = audit_live_comedy_show(dict(receipt, **{key: value}))
                    self.assertFalse(report.passed)
                    self.assertIn("missing_" + key, report.failure_reasons)


if __name__ == "__main__":
    unittest.main()
