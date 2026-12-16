"""TDD tests for R-07 benchmark_builder L3 readiness gate and safe JSONL export."""
import json
import tempfile
import unittest
from pathlib import Path

from models.manager.eval.benchmark_builder import (
    CORE_SLICES,
    build_managerbench_v2,
    export_suite_jsonl,
    summarize_suite,
    validate_l3_readiness,
)


def _make_real_traces(n: int) -> list[dict]:
    traces = []
    for i in range(n):
        sl = CORE_SLICES[i % len(CORE_SLICES)]
        action = "pass" if i % 2 == 0 else "send_message"
        traces.append({
            "case_id": f"real_case_{i:03d}",
            "prompt": f"Real user trace #{i} in slice {sl} (email user{i}@example.com)",
            "expected_action": action,
            "slice_name": sl,
            "locale": "ja" if i % 2 == 0 else "en",
            "is_synthetic": False,
            "source_dataset": "anicca_real_trace",
        })
    return traces


class BenchmarkBuilderTest(unittest.TestCase):
    def test_validate_l3_readiness_blocks_synthetic_templates_fail_closed(self):
        cases = build_managerbench_v2(target_size=100)
        summary = summarize_suite(cases)
        self.assertEqual(summary["total"], 100)
        self.assertEqual(summary["real_count"], 0)

        gate = validate_l3_readiness(cases, min_real_cases=100)
        self.assertFalse(gate["passes"])
        self.assertIn("synthetic_cases_present:100", gate["blockers"])
        self.assertIn("real_cases_below_min:0<100", gate["blockers"])

    def test_validate_l3_readiness_passes_for_balanced_real_traces_and_scrubs_pii(self):
        traces = _make_real_traces(50)
        cases = build_managerbench_v2(target_size=50, real_traces=traces)
        self.assertTrue(all(not c.is_synthetic for c in cases))
        self.assertTrue(all("example.com" not in c.prompt for c in cases))

        gate = validate_l3_readiness(cases, min_real_cases=50)
        self.assertTrue(gate["passes"], gate["blockers"])
        self.assertEqual(gate["blockers"], [])

    def test_export_suite_jsonl_refuses_synthetic_by_default_and_writes_clean_jsonl(self):
        synth_cases = build_managerbench_v2(target_size=10)
        real_cases = build_managerbench_v2(target_size=10, real_traces=_make_real_traces(10))

        with tempfile.TemporaryDirectory() as td:
            out_synth = Path(td) / "synth.jsonl"
            with self.assertRaises(ValueError):
                export_suite_jsonl(synth_cases, out_synth)

            out_real = Path(td) / "real.jsonl"
            count = export_suite_jsonl(real_cases, out_real)
            self.assertEqual(count, 10)
            lines = out_real.read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(lines), 10)
            first = json.loads(lines[0])
            self.assertFalse(first["is_synthetic"])
            self.assertEqual(first["source_dataset"], "anicca_real_trace")


if __name__ == "__main__":
    unittest.main()
