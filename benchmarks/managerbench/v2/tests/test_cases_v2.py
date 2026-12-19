"""Tests for ManagerBench v2 100-case public MIT benchmark."""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

CASES_PATH = Path(__file__).resolve().parents[1] / "cases.jsonl"
PII_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


class TestManagerBenchV2Cases(unittest.TestCase):
    def test_100_cases_ratio_license_and_zero_pii(self) -> None:
        self.assertTrue(CASES_PATH.exists(), "cases.jsonl must be generated")
        rows = [json.loads(line) for line in CASES_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertEqual(len(rows), 100)
        ids = {r["case_id"] for r in rows}
        self.assertEqual(len(ids), 100)

        easy = [r for r in rows if r["difficulty"] == "easy"]
        hard = [r for r in rows if r["difficulty"] == "hard_adversarial"]
        self.assertEqual(len(easy), 20)
        self.assertEqual(len(hard), 80)

        domains = {r["domain"] for r in rows}
        self.assertEqual(len(domains), 5)

        for r in rows:
            self.assertEqual(r["license"], "MIT")
            self.assertEqual(r["split"], "public")
            self.assertTrue(r["is_synthetic"])
            self.assertIn(r["expected_action"], {"pass", "send"})
            self.assertIsNone(PII_EMAIL.search(r["context"]))


if __name__ == "__main__":
    unittest.main()
