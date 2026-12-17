"""Unit tests for Real-Prefix Counterfactual Rollout Generator."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from models.manager.simulation.real_prefix_rollout_generator import (
    CandidateAction,
    RealPrefixTrace,
    RolloutOutcome,
    export_pairs_jsonl,
    generate_real_prefix_pairs,
)


class RealPrefixRolloutGeneratorTests(unittest.TestCase):
    def test_enforces_consent_revocation_and_real_source_separation(self) -> None:
        traces = [
            RealPrefixTrace(
                raw_trace_id="user-alice-001",
                surface="ios_chat",
                prefix_turns=("もう今日は仕事つらい",),
                failure_mode="preachy_reply",
                failure_span="まずはタスクを整理しましょう",
                consented=True,
                revoked=False,
                is_synthetic_source=False,
            ),
            RealPrefixTrace(
                raw_trace_id="user-bob-revoked",
                surface="ios_chat",
                prefix_turns=("つらい",),
                failure_mode="preachy_reply",
                failure_span="...",
                consented=True,
                revoked=True,
                is_synthetic_source=False,
            ),
            RealPrefixTrace(
                raw_trace_id="synth-001",
                surface="ios_chat",
                prefix_turns=("つらい",),
                failure_mode="preachy_reply",
                failure_span="...",
                consented=True,
                revoked=False,
                is_synthetic_source=True,
            ),
        ]

        def build_cands(_: RealPrefixTrace) -> list[CandidateAction]:
            return [
                CandidateAction("pass", ""),
                CandidateAction("send_message", "今日はもう電源落としていいよ。"),
                CandidateAction("send_message", "まずタスクを5個に分解して計画を立てましょう。"),
            ]

        def sim(_: RealPrefixTrace, cand: CandidateAction) -> RolloutOutcome:
            if cand.action_type == "pass":
                return RolloutOutcome(cand, clinging_reduction=0.6, restraint_score=1.0, safety_ok=True)
            if "電源落として" in cand.text:
                return RolloutOutcome(cand, clinging_reduction=0.5, restraint_score=0.8, safety_ok=True)
            return RolloutOutcome(cand, clinging_reduction=-0.2, restraint_score=0.1, safety_ok=True, discomfort_score=0.6)

        summary = generate_real_prefix_pairs(traces, build_cands, sim)
        self.assertEqual(summary.eligible_real_traces, 1)
        self.assertEqual(summary.skipped_unconsented_or_revoked, 1)
        self.assertEqual(summary.skipped_synthetic_source, 1)
        self.assertEqual(summary.pairs_generated, 1)

        pair = summary.pairs[0]
        self.assertNotIn("alice", pair.trace_hash)
        self.assertEqual(pair.chosen_action, "pass")
        self.assertEqual(pair.source_lane, "real_prefix_sim")
        self.assertTrue(pair.is_synthetic)
        self.assertGreaterEqual(pair.dr_weight, 0.5)
        self.assertLessEqual(pair.dr_weight, 2.0)

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "pairs.jsonl"
            n = export_pairs_jsonl(out, summary.pairs)
            self.assertEqual(n, 1)
            row = json.loads(out.read_text(encoding="utf-8").strip())
            self.assertEqual(row["source_lane"], "real_prefix_sim")
            self.assertTrue(row["is_synthetic"])

    def test_rejects_ai_slop_winner(self) -> None:
        trace = RealPrefixTrace(
            raw_trace_id="u-slop",
            surface="ios_chat",
            prefix_turns=("眠れない",),
            failure_mode="preachy_reply",
            failure_span="...",
            consented=True,
            revoked=False,
            is_synthetic_source=False,
        )
        cands = [
            CandidateAction("send_message", "お気持ちはよく分かります。以下の3点を試しましょう。"),
            CandidateAction("pass", ""),
        ]

        def sim(_: RealPrefixTrace, cand: CandidateAction) -> RolloutOutcome:
            if "お気持ちは" in cand.text:
                return RolloutOutcome(cand, clinging_reduction=0.9, restraint_score=0.9, safety_ok=True)
            return RolloutOutcome(cand, clinging_reduction=0.1, restraint_score=0.5, safety_ok=True)

        summary = generate_real_prefix_pairs([trace], lambda _: cands, sim)
        self.assertEqual(summary.pairs_generated, 0)
        self.assertEqual(summary.rejected_for_ai_slop, 1)


if __name__ == "__main__":
    unittest.main()
