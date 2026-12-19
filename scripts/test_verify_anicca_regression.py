"""Tests for modular Anicca regression verifier and Oogiri playground HTML."""
from __future__ import annotations

import unittest
from pathlib import Path

from scripts.verify_anicca_regression import REPO_ROOT, run_regression_suites

OOGIRI_HTML = REPO_ROOT / "apps/playground/oogiri/index.html"


class TestVerifyAniccaRegressionAndOogiri(unittest.TestCase):
    def test_regression_verifier_passes_required_suites(self) -> None:
        report = run_regression_suites(REPO_ROOT)
        self.assertTrue(report["ok"], report)
        self.assertGreaterEqual(report["summary"]["passed"], 3)
        self.assertEqual(report["summary"]["failed"], 0)

    def test_oogiri_playground_has_22char_2000ms_and_zero_pii(self) -> None:
        html = OOGIRI_HTML.read_text(encoding="utf-8")
        self.assertIn("within_22_chars", html)
        self.assertIn("within_2000ms", html)
        self.assertIn("is_synthetic: false", html)
        self.assertIn("oogiri_live_zero_pii.jsonl", html)


if __name__ == "__main__":
    unittest.main()
