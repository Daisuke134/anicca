"""Tests for compile_founder_labels.py."""
from pathlib import Path
import tempfile
import unittest

from models.manager.eval.compile_founder_labels import (
    DEFAULT_INPUT,
    compile_labels,
    load_twin_labels,
    write_compiled,
)


class CompileFounderLabelsTest(unittest.TestCase):
    def test_compile_real_founder_labels_preserves_twin_scope(self):
        rows = load_twin_labels(DEFAULT_INPUT)
        self.assertGreaterEqual(len(rows), 18)
        compiled = compile_labels(rows)
        self.assertEqual(len(compiled["judge_few_shot"]), len(rows))
        self.assertGreaterEqual(len(compiled["dpo_pairs"]), 1)
        self.assertGreaterEqual(len(compiled["sft_seeds"]), 2)
        for item in compiled["judge_few_shot"]:
            self.assertEqual(item["twin_id"], "daisuke-001")
            self.assertEqual(item["scope"], "personal_twin_preference")

        with tempfile.TemporaryDirectory() as td:
            counts = write_compiled(compiled, Path(td))
            self.assertEqual(counts["judge_few_shot"], len(rows))
            self.assertTrue((Path(td) / "judge_few_shot.jsonl").exists())
            self.assertTrue((Path(td) / "dpo_pairs.jsonl").exists())
            self.assertTrue((Path(td) / "sft_seeds.jsonl").exists())


if __name__ == "__main__":
    unittest.main()
