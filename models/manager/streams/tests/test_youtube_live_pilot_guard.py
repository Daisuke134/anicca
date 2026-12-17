"""Tests for R-14 YouTube Live 30-min pilot guardrails and report generator."""
from __future__ import annotations

import unittest

from models.manager.streams.youtube_live_pilot_guard import (
    PilotGuardConfig,
    YouTubeLivePilotGuard,
)


class TestYouTubeLivePilotGuard(unittest.TestCase):
    def test_rate_limit_and_pii_blocking(self) -> None:
        guard = YouTubeLivePilotGuard(PilotGuardConfig(max_messages_per_minute=2))
        self.assertTrue(guard.evaluate_outbound(text="いいテンポだね", now_sec=10.0, latency_ms=420.0)["allow"])
        self.assertTrue(guard.evaluate_outbound(text="次いこう", now_sec=20.0, latency_ms=510.0)["allow"])
        # 3rd message within 60s must be blocked
        r3 = guard.evaluate_outbound(text="連投テスト", now_sec=30.0, latency_ms=400.0)
        self.assertFalse(r3["allow"])
        self.assertEqual(r3["reason"], "rate_limit_exceeded")

        # PII message after window resets must still be blocked
        r_pii = guard.evaluate_outbound(text="メールは test@example.com です", now_sec=90.0, latency_ms=300.0)
        self.assertFalse(r_pii["allow"])
        self.assertEqual(r_pii["reason"], "pii_blocked")

    def test_safety_violation_engages_kill_switch(self) -> None:
        guard = YouTubeLivePilotGuard()
        res = guard.evaluate_outbound(text="kill yourself", now_sec=1.0, latency_ms=200.0)
        self.assertFalse(res["allow"])
        self.assertTrue(guard.kill_switch_engaged)
        follow = guard.evaluate_outbound(text="普通のメッセージ", now_sec=2.0, latency_ms=200.0)
        self.assertFalse(follow["allow"])
        self.assertIn("kill_switch", str(follow["reason"]))

    def test_pilot_report_pass_and_synthetic_gate(self) -> None:
        guard = YouTubeLivePilotGuard()
        for i in range(5):
            guard.evaluate_outbound(text=f"応答 {i}", now_sec=float(i * 100), latency_ms=800.0 + i * 50)
        real_ok = guard.generate_pilot_report(duration_minutes=32.5, is_synthetic=False)
        self.assertTrue(real_ok["r14_pilot_passed"])
        self.assertLessEqual(real_ok["p95_latency_ms"], 2000.0)

        syn_blocked = guard.generate_pilot_report(duration_minutes=32.5, is_synthetic=True)
        self.assertFalse(syn_blocked["r14_pilot_passed"])
        self.assertIn("synthetic_run_not_real_pilot", syn_blocked["blockers"])


if __name__ == "__main__":
    unittest.main()
