import json
import unittest
from pathlib import Path

from scripts.oss_first_audit import audit_oss_registry

REGISTRY_PATH = Path(__file__).resolve().parents[1] / "docs/superpowers/specs/oss-adoption-registry.json"


class OssFirstAuditTests(unittest.TestCase):
    def test_repo_registry_passes_rule_free_oss_first(self):
        data = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        report = audit_oss_registry(data["candidates"])
        self.assertTrue(report.passed, report.violations)
        self.assertEqual(report.total_candidates, 4)
        self.assertEqual(report.measured_count, 1)
        self.assertEqual(report.not_yet_measured_count, 3)

    def test_rejects_archived_copyleft_and_unverified_measured_claims(self):
        bad = [
            {
                "problem_domain": "R-08",
                "repo": "pipecat-ai/pipecat-flows",
                "url": "https://github.com/pipecat-ai/pipecat-flows",
                "license": "BSD-2-Clause",
                "archived": True,
                "maintenance_status": "archived",
                "security_reviewed": False,
                "operating_requirements": "",
                "measurement_status": "measured",
                "evidence_uri": "",
            },
            {
                "problem_domain": "R-05",
                "repo": "example/agpl-tool",
                "url": "https://github.com/example/agpl-tool",
                "license": "AGPL-3.0",
                "archived": False,
                "maintenance_status": "active",
                "security_reviewed": True,
                "operating_requirements": "Docker",
                "measurement_status": "not_yet_measured",
            },
        ]
        report = audit_oss_registry(bad)
        self.assertFalse(report.passed)
        reasons = {v["reason"] for v in report.violations}
        self.assertIn("repository_archived_or_unverified", reasons)
        self.assertIn("measured_without_evidence_uri", reasons)
        self.assertIn("non_permissive_or_unknown_license:AGPL-3.0", reasons)


if __name__ == "__main__":
    unittest.main()
