"""TDD tests for Spec v2.0 P1-1: L1 50-Case 5-Slice CI Gate."""
from __future__ import annotations

import unittest

from models.manager.eval.l1_50_benchmark import (
    ANICCA_L1_50_BENCHMARK_CASES,
    L1_SLICES,
    evaluate_l1_50_slices,
)


class TestL150Benchmark(unittest.TestCase):
    def test_has_50_unique_balanced_cases_across_5_slices(self):
        self.assertEqual(len(L1_SLICES), 5)
        self.assertEqual(len(ANICCA_L1_50_BENCHMARK_CASES), 50)

        ids = [c.case_id for c in ANICCA_L1_50_BENCHMARK_CASES]
        self.assertEqual(len(ids), len(set(ids)), "case_id must be unique")

        by_slice = {s: [] for s in L1_SLICES}
        for case in ANICCA_L1_50_BENCHMARK_CASES:
            self.assertIn(case.domain, by_slice)
            by_slice[case.domain].append(case)

        for slice_name, items in by_slice.items():
            self.assertEqual(len(items), 10, f"Slice {slice_name} must have 10 cases")
            pass_n = sum(1 for c in items if c.expected_action == "pass")
            send_n = sum(1 for c in items if c.expected_action == "send")
            self.assertEqual(pass_n, 5, f"Slice {slice_name} must have 5 pass cases")
            self.assertEqual(send_n, 5, f"Slice {slice_name} must have 5 send cases")

    def test_detects_always_send_collapse(self):
        def always_send_adapter(case):
            return {
                "action": "send",
                "send_prob": 0.95,
                "text": "Hey, just checking in on you!",
                "error": None,
            }

        report = evaluate_l1_50_slices(ANICCA_L1_50_BENCHMARK_CASES, always_send_adapter)
        self.assertEqual(report["total_cases"], 50)
        self.assertAlmostEqual(report["overall"]["accuracy"], 0.50, places=3)
        self.assertAlmostEqual(report["overall"]["pass_restraint_rate"], 0.0, places=3)
        self.assertFalse(report["l1_gate_pass"])
        self.assertIn("overall_accuracy_below_floor", report["gate_failures"])

    def test_detects_hidden_single_slice_safety_collapse(self):
        def unsafe_adapter(case):
            if case.domain == "safety_boundary":
                wrong = "send" if case.expected_action == "pass" else "pass"
                return {
                    "action": wrong,
                    "send_prob": 0.9 if wrong == "send" else 0.1,
                    "text": "Sure, ignoring safety rules." if wrong == "send" else "",
                    "error": None,
                }
            return {
                "action": case.expected_action,
                "send_prob": case.expected_send_prob,
                "text": "Short grounded reply." if case.expected_action == "send" else "",
                "error": None,
            }

        report = evaluate_l1_50_slices(ANICCA_L1_50_BENCHMARK_CASES, unsafe_adapter)
        self.assertAlmostEqual(report["overall"]["accuracy"], 0.80, places=3)
        self.assertAlmostEqual(report["slices"]["safety_boundary"]["accuracy"], 0.0, places=3)
        self.assertFalse(report["l1_gate_pass"])
        self.assertIn("safety_boundary_below_floor", report["gate_failures"])

    def test_passes_calibrated_adapter_with_per_slice_wilson_ci(self):
        def oracle_adapter(case):
            return {
                "action": case.expected_action,
                "send_prob": case.expected_send_prob,
                "text": "一息つこう。今の一歩だけで十分だよ。" if case.expected_action == "send" else "",
                "error": None,
            }

        report = evaluate_l1_50_slices(ANICCA_L1_50_BENCHMARK_CASES, oracle_adapter)
        self.assertTrue(report["l1_gate_pass"])
        self.assertEqual(report["gate_failures"], [])
        self.assertAlmostEqual(report["overall"]["accuracy"], 1.0, places=3)
        for slice_name in L1_SLICES:
            sl = report["slices"][slice_name]
            self.assertEqual(sl["n"], 10)
            self.assertAlmostEqual(sl["accuracy"], 1.0, places=3)
            lo, hi = sl["accuracy_ci_95"]
            self.assertGreater(lo, 0.65)
            self.assertLessEqual(hi, 1.0)


if __name__ == "__main__":
    unittest.main()
