"""Unit tests for evals/connectors/oss_stack.py."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import oss_stack as osstack


class TestOssStack(unittest.TestCase):
    def test_probe_stack_lists_all_five_layers(self) -> None:
        report = osstack.probe_stack()
        self.assertTrue(report["ok"])
        keys = {c["key"] for c in report["connectors"]}
        self.assertEqual(keys, {"edsl", "concordia", "oasis", "dowhy", "obp"})
        self.assertEqual(report["count"], 5)

    def test_edsl_order_effect_plan_reverses_options(self) -> None:
        plan = osstack.build_edsl_order_effect_plan("Which reply helps?", ["A", "B", "C"])
        self.assertEqual(plan["connector"], "edsl")
        self.assertEqual(plan["arms"][0]["options"], ["A", "B", "C"])
        self.assertEqual(plan["arms"][1]["options"], ["C", "B", "A"])


if __name__ == "__main__":
    unittest.main()
