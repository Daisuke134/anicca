"""Unit tests for external Pangram AI detection & Blind Multi-User Turing audit."""

from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from models.manager.eval.human_likeness_audit import (
    BlindTuringCase,
    audit_external_ai_detection,
    create_blind_ab_pairs,
    detect_local_ai_slop,
    score_blind_turing_votes,
)


class HumanLikenessAuditTests(unittest.TestCase):
    def test_pangram_never_fabricates_score_without_api_key(self) -> None:
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("PANGRAM_API_KEY", None)
            res = audit_external_ai_detection("今日はもう寝ようぜ。", is_synthetic=False)
        self.assertEqual(res.status, "unmeasured_no_api_key")
        self.assertIsNone(res.ai_likelihood)
        self.assertTrue(res.passed_local_slop_check)

    def test_pangram_parses_real_external_response(self) -> None:
        def fake_post(endpoint: str, payload: bytes, headers: dict[str, str], timeout_s: float) -> dict[str, float]:
            self.assertEqual(headers["x-api-key"], "test-key")
            return {"ai_likelihood": 0.07}

        res = audit_external_ai_detection(
            "それ、たぶん水飲んで寝たら半分解決するやつ。",
            api_key="test-key",
            http_post=fake_post,
        )
        self.assertEqual(res.status, "measured_external_pangram")
        self.assertEqual(res.ai_likelihood, 0.07)
        self.assertTrue(res.passed_local_slop_check)

    def test_local_ai_slop_catches_counseling_and_meta_tells(self) -> None:
        flags = detect_local_ai_slop("お気持ちはよく分かります。以下の3点を試しましょう。\n1. 深呼吸\n2. 散歩")
        self.assertIn("jp_ai_meta", flags)
        self.assertIn("counselor_cliche", flags)
        self.assertIn("structured_list_in_chat", flags)

    def test_blind_turing_enforces_real_only_and_fool_rate_gate(self) -> None:
        cases = [
            BlindTuringCase(
                case_id=f"real-{i}",
                context_summary="late night burnout",
                human_reply="もう今日は電源落として寝なよ",
                anicca_reply="今日はもう布団に入っていいよ",
                is_synthetic=False,
            )
            for i in range(20)
        ] + [
            BlindTuringCase(
                case_id="synth-1",
                context_summary="synthetic",
                human_reply="a",
                anicca_reply="b",
                is_synthetic=True,
            )
        ]
        pairs = create_blind_ab_pairs(cases, seed=7)
        votes: dict[str, str] = {}
        for idx, p in enumerate(pairs):
            anicca_side = "B" if p.human_side == "A" else "A"
            # 10 of 20 real votes choose Anicca (50% indistinguishable)
            votes[p.case_id] = anicca_side if idx < 10 else p.human_side

        summary = score_blind_turing_votes(pairs, votes, require_real_only=True)
        self.assertEqual(summary.real_voted, 20)
        self.assertEqual(summary.synthetic_voted, 1)
        self.assertEqual(summary.fool_rate, 0.5)
        self.assertTrue(summary.passes_turing_gate)
        self.assertEqual(summary.gate_reasons, ())


if __name__ == "__main__":
    unittest.main()
