#!/usr/bin/env python3
"""Offline tests for the ogiri prompt-length measurement (no model calls)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import measure_ogiri_prompt as measure  # noqa: E402

CONFIG = HERE / "ogiri-prompt-variants.json"


class MeasureOgiriPromptTest(unittest.TestCase):
    def setUp(self) -> None:
        self.config = json.loads(CONFIG.read_text(encoding="utf-8"))

    def test_new_prompt_is_at_most_half_the_old_template(self) -> None:
        old = len(self.config["variants"]["old"]["template"])
        new = len(self.config["variants"]["new"]["template"])
        self.assertLessEqual(new * 2, old)

    def test_new_prompt_asks_for_one_answer_of_about_15_chars(self) -> None:
        template = self.config["variants"]["new"]["template"]
        self.assertIn("15字", template)
        self.assertIn("答え", template)
        self.assertNotIn("説明", template)

    def test_measure_reports_chars_and_p50_without_fake_win_rate(self) -> None:
        rows = [
            {"variant": "old", "response": "あ" * 30, "latency_ms": 100},
            {"variant": "old", "response": "あ" * 40, "latency_ms": 300},
            {"variant": "new", "response": "い" * 15, "latency_ms": 200},
            {"variant": "new", "response": "い" * 17, "latency_ms": 400},
        ]
        result = measure.measure(self.config, rows)
        self.assertEqual(result["variants"]["old"]["avg_chars"], 35)
        self.assertEqual(result["variants"]["new"]["avg_chars"], 16)
        self.assertEqual(result["variants"]["old"]["p50_latency_ms"], 200)
        self.assertEqual(result["variants"]["new"]["p50_latency_ms"], 300)
        self.assertEqual(result["win_rate"], "not measured")
        self.assertEqual(result["funniness"], "NOT_MEASURED")
        self.assertIn("win_rate not measured", measure.metrics_line(result))

    def test_win_rate_requires_a_judge_verdict_for_every_row(self) -> None:
        rows = [
            {"variant": "old", "response": "あ" * 30, "winner": "new"},
            {"variant": "new", "response": "い" * 15, "winner": "new"},
            {"variant": "new", "response": "い" * 15, "winner": "old"},
            {"variant": "new", "response": "い" * 15, "winner": "tie"},
        ]
        result = measure.measure(self.config, rows)
        self.assertEqual(result["win_rate"], "0.667")

    def test_missing_latency_is_not_zero(self) -> None:
        rows = [
            {"variant": "old", "response": "あ" * 30},
            {"variant": "new", "response": "い" * 15},
        ]
        result = measure.measure(self.config, rows)
        self.assertEqual(result["variants"]["old"]["p50_latency_ms"], "not measured")
        self.assertEqual(result["variants"]["new"]["p50_latency_ms"], "not measured")

    def test_cli_writes_metrics_json(self) -> None:
        with tempfile.TemporaryDirectory(prefix=".ogiri-test-", dir=HERE) as tmp:
            root = Path(tmp)
            old = root / "old.jsonl"
            new = root / "new.jsonl"
            output = root / "metrics.json"
            old.write_text(
                json.dumps({"variant": "old", "response": "あ" * 30, "latency_ms": 100}) + "\n",
                encoding="utf-8",
            )
            new.write_text(
                json.dumps({"variant": "new", "response": "い" * 15, "latency_ms": 200}) + "\n",
                encoding="utf-8",
            )
            import contextlib
            import io

            with contextlib.redirect_stdout(io.StringIO()):
                sys.argv = [
                    "measure_ogiri_prompt.py",
                    "--config",
                    str(CONFIG),
                    "--responses",
                    str(old),
                    str(new),
                    "--output",
                    str(output),
                ]
                measure.main()
            result = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(result["variants"]["new"]["avg_chars"], 15)
            self.assertEqual(result["win_rate"], "not measured")


if __name__ == "__main__":
    unittest.main()
