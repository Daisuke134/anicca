import unittest

from models.manager.eval.realtime_latency_audit import audit_realtime_records


def _make_record(**overrides):
    base = {
        "model_version": "manager-v2.1",
        "candidates": ["speak_short", "pass"],
        "selected_action": "speak_short",
        "delivery_timestamp": "2026-12-17T03:00:00Z",
        "mic_to_playback_ms": 850,
        "is_synthetic": False,
        "surface": "anicca_world",
        "barge_in_interrupted": False,
        "false_speak": False,
        "missed_cue": False,
    }
    base.update(overrides)
    return base


class RealtimeLatencyAuditTests(unittest.TestCase):
    def test_passes_under_2000ms_slo_and_computes_rates(self):
        records = [
            _make_record(mic_to_playback_ms=600, surface="anicca_world"),
            _make_record(mic_to_playback_ms=900, barge_in_interrupted=True, surface="live_voice"),
            _make_record(mic_to_playback_ms=1100, false_speak=True, surface="live_voice"),
            _make_record(mic_to_playback_ms=1500, missed_cue=True, selected_action="pass"),
            _make_record(mic_to_playback_ms=1900),
        ]
        report = audit_realtime_records(records)
        self.assertTrue(report.passed)
        self.assertEqual(report.valid_real_records, 5)
        self.assertEqual(report.rejected_synthetic, 0)
        self.assertEqual(report.mic_to_playback_p50_ms, 1100.0)
        self.assertEqual(report.mic_to_playback_p95_ms, 1900.0)
        self.assertEqual(report.barge_in_interruption_rate, 0.2)
        self.assertEqual(report.false_speak_rate, 0.2)
        self.assertEqual(report.missed_cue_rate, 0.2)
        self.assertEqual(report.surfaces["live_voice"], 2)

    def test_fails_when_p95_reaches_or_exceeds_2000ms(self):
        records = [
            _make_record(mic_to_playback_ms=700),
            _make_record(mic_to_playback_ms=900),
            _make_record(mic_to_playback_ms=2000),
        ]
        report = audit_realtime_records(records)
        self.assertFalse(report.passed)
        self.assertTrue(any(r.startswith("p95_exceeds_slo:") for r in report.failure_reasons))

    def test_rejects_synthetic_and_missing_required_fields_fail_closed(self):
        records = [
            _make_record(is_synthetic=True, mic_to_playback_ms=100),
            {"model_version": "v1", "mic_to_playback_ms": 100},  # missing is_synthetic -> rejected
            _make_record(candidates=[]),  # missing candidates
        ]
        report = audit_realtime_records(records)
        self.assertFalse(report.passed)
        self.assertEqual(report.valid_real_records, 0)
        self.assertEqual(report.rejected_synthetic, 2)
        self.assertEqual(report.missing_required_fields, 1)
        self.assertIn("no_valid_real_records", report.failure_reasons)


if __name__ == "__main__":
    unittest.main()
