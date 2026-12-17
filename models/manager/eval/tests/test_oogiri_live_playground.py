"""Unit tests for live Oogiri playground evaluator and RL difficulty calibrator."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from models.manager.eval.oogiri_live_playground import (
    OogiriLiveTurn,
    append_zero_pii_record,
    calibrate_rl_difficulty_mix,
    evaluate_live_oogiri_turn,
    hash_session_id,
    summarize_live_oogiri,
)


class OogiriLivePlaygroundTests(unittest.TestCase):
    def test_live_oogiri_enforces_brevity_and_zero_pii_jsonl(self) -> None:
        session = hash_session_id("@raw_user_handle")
        self.assertNotIn("raw_user_handle", session)
        good = evaluate_live_oogiri_turn(
            OogiriLiveTurn(
                turn_id="t1",
                surface="jigoku_oogiri",
                session_hash=session,
                prompt="絶対に流行らないAIアプリの特徴とは？",
                response="起動すると説教してくる",
                latency_ms=620.0,
                is_synthetic=False,
                laughter_count=5,
                upvote_count=3,
                beat_human_crowd=True,
            )
        )
        bad = evaluate_live_oogiri_turn(
            OogiriLiveTurn(
                turn_id="t2",
                surface="jigoku_oogiri",
                session_hash=session,
                prompt="絶対に流行らないAIアプリの特徴とは？",
                response="面白い回答を考えました：起動するとめちゃくちゃ長く説教してくるアプリです（解説）",
                latency_ms=2500.0,
                is_synthetic=False,
                cringe_or_stop_count=1,
                beat_human_crowd=False,
            )
        )
        self.assertTrue(good.passed_hard_gates)
        self.assertFalse(bad.passed_hard_gates)
        self.assertFalse(bad.brevity_ok)
        self.assertFalse(bad.latency_ok)

        summary = summarize_live_oogiri([good, bad])
        self.assertEqual(summary.real_turns, 2)
        self.assertEqual(summary.real_laughter_turn_rate, 0.5)
        self.assertEqual(summary.real_crowd_win_rate, 0.5)

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "oogiri.jsonl"
            append_zero_pii_record(out, good)
            saved = json.loads(out.read_text(encoding="utf-8").strip())
            self.assertEqual(saved["turn_id"], "t1")
            self.assertNotIn("prompt", saved)
            self.assertNotIn("response", saved)

    def test_rl_difficulty_calibrator_builds_20_80_mix_in_nibbling_band(self) -> None:
        cases = (
            [{"case_id": f"imp-{i}", "base_pass_rate": 0.0} for i in range(10)]
            + [{"case_id": f"triv-{i}", "base_pass_rate": 0.99} for i in range(10)]
            + [{"case_id": f"easy-{i}", "base_pass_rate": 0.70} for i in range(30)]
            + [{"case_id": f"hard-{i}", "base_pass_rate": 0.30} for i in range(90)]
        )
        report = calibrate_rl_difficulty_mix(cases, target_total=100, easy_ratio=0.20)
        self.assertEqual(report.easy_count, 20)
        self.assertEqual(report.hard_count, 80)
        self.assertEqual(report.dropped_impossible_count, 10)
        self.assertEqual(report.dropped_trivial_count, 10)
        self.assertAlmostEqual(report.mean_base_pass_rate, 0.38, places=2)
        self.assertTrue(report.in_nibbling_band)


if __name__ == "__main__":
    unittest.main()
