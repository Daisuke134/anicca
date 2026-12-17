import importlib.util
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parent / "pr_path_overlap_guard.py"
SPEC = importlib.util.spec_from_file_location("pr_path_overlap_guard", MODULE_PATH)
assert SPEC and SPEC.loader
MOD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MOD)


class PrPathOverlapGuardTest(unittest.TestCase):
    def test_disjoint_single_domain_prs_pass(self) -> None:
        report = MOD.analyze_pr_overlaps(
            {
                "PR-1": ["apps/anicca-aside/sidepanel.js"],
                "PR-2": ["apps/landing/marketing/pages/en.html"],
                "PR-3": ["models/manager/api/server.py"],
            }
        )
        self.assertTrue(report["passes"])
        self.assertEqual(report["overlapping_pr_count"], 0)
        self.assertEqual(report["overlap_ratio"], 0.0)
        self.assertEqual(report["blockers"], [])

    def test_does_not_truncate_beyond_100_files(self) -> None:
        pr1_files = [f"models/manager/eval/file_{i}.py" for i in range(120)]
        pr2_files = ["models/manager/eval/file_119.py"]
        report = MOD.analyze_pr_overlaps({"PR-1": pr1_files, "PR-2": pr2_files})
        self.assertFalse(report["passes"])
        self.assertEqual(report["overlapping_pr_count"], 2)
        self.assertIn("models/manager/eval/file_119.py", report["shared_paths"])

    def test_flags_multi_domain_blast_radius(self) -> None:
        report = MOD.analyze_pr_overlaps(
            {
                "PR-wide": [
                    "apps/mobile/a.swift",
                    "apps/landing/b.html",
                    "models/manager/api/c.py",
                ]
            },
            max_domains_per_pr=2,
        )
        self.assertFalse(report["passes"])
        self.assertIn("PR-wide", report["multi_domain_prs"])
        self.assertEqual(MOD.classify_domain("COMPANY.md"), "pitch_ssot")


if __name__ == "__main__":
    unittest.main()
