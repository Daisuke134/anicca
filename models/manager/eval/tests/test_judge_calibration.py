"""Tests for R-11 LLM judge calibration gate and Blind Turing HTML UI."""
from __future__ import annotations

import unittest
from pathlib import Path

from models.manager.eval.judge_calibration import (
    JudgeCalibrationRecord,
    evaluate_failure_mode_calibration,
)

UI_HTML = Path(__file__).resolve().parents[1] / "r11_blind_turing_ui.html"


class TestJudgeCalibrationAndUi(unittest.TestCase):
    def test_calibrated_judge_passes(self) -> None:
        rows = []
        # 35 real fails (32 TP, 3 FN -> TPR = 0.914) + 35 real passes (32 TN, 3 FP -> TNR = 0.914)
        for i in range(35):
            rows.append(JudgeCalibrationRecord("clinging_followup", True, i < 32, is_synthetic=False))
            rows.append(JudgeCalibrationRecord("clinging_followup", False, i >= 32, is_synthetic=False))
        res = evaluate_failure_mode_calibration(rows)
        self.assertTrue(res["r11_judge_calibrated"])
        mode = res["failure_modes"]["clinging_followup"]
        self.assertGreaterEqual(mode["tpr"], 0.85)
        self.assertGreaterEqual(mode["tnr"], 0.85)

    def test_sample_floor_and_tpr_failures_block_promotion(self) -> None:
        rows = [
            JudgeCalibrationRecord("ai_slop_sycophancy", True, i < 10, is_synthetic=False)
            for i in range(20)
        ] + [
            JudgeCalibrationRecord("ai_slop_sycophancy", False, False, is_synthetic=False)
            for _ in range(20)
        ]
        res = evaluate_failure_mode_calibration(rows)
        self.assertFalse(res["r11_judge_calibrated"])
        blockers = res["failure_modes"]["ai_slop_sycophancy"]["blockers"]
        self.assertTrue(any("human_pass_below_floor" in b for b in blockers))
        self.assertTrue(any("tpr_below_threshold" in b for b in blockers))

    def test_synthetic_labels_are_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "Synthetic"):
            evaluate_failure_mode_calibration([
                JudgeCalibrationRecord("clinging_followup", True, True, is_synthetic=True)
            ])

    def test_blind_turing_ui_has_zero_pii_and_wilson_ci(self) -> None:
        html = UI_HTML.read_text(encoding="utf-8")
        self.assertIn("is_synthetic: false", html)
        self.assertIn("sha256Hex", html)
        self.assertIn("wilson95", html)
        self.assertIn("r11_blind_turing_zero_pii.jsonl", html)


if __name__ == "__main__":
    unittest.main()
