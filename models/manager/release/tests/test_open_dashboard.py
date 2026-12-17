"""Unit tests for the R-20 Open Release Dashboard generator and MOF verification."""

from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path

from models.manager.release.build_open_dashboard import (
    DEFAULT_OUTPUT,
    build_open_dashboard,
)
from models.manager.release.release_gate import (
    DEFAULT_MANIFEST,
    DEFAULT_STATUS,
    evaluate_release_readiness,
)


class OpenDashboardTests(unittest.TestCase):
    def test_generated_dashboard_contains_no_draft_or_placeholder_markers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "open_dashboard.html"
            build_open_dashboard(output_path=out, generated_at="2026-12-17T11:40:00Z")
            html_text = out.read_text(encoding="utf-8")
        self.assertIn("Anicca Manager — R-20 Open Release Dashboard", html_text)
        self.assertIn("Strict Synthetic vs. Real Data Separation", html_text)
        self.assertIn("ampersand-v0.1", html_text)
        self.assertNotRegex(html_text, re.compile(r"(?im)^(?:#.*|status:.*)?\bdraft\b|\b(todo|tbd|placeholder)\b(?![=])"))

    def test_mof_manifest_verifies_open_dashboard_component(self) -> None:
        self.assertTrue(DEFAULT_OUTPUT.exists(), "models/manager/release/open_dashboard.html must exist")
        manifest = json.loads(DEFAULT_MANIFEST.read_text(encoding="utf-8"))
        status = json.loads(DEFAULT_STATUS.read_text(encoding="utf-8"))
        report = evaluate_release_readiness(
            manifest,
            roadmap_status=status,
            inspect_artifacts=True,
        )
        self.assertIn("open_dashboard", report["components_ok"])
        self.assertNotIn("component_url_unverified:open_dashboard", report["blockers"])
        self.assertNotIn("document_unfinished:open_dashboard", report["blockers"])


if __name__ == "__main__":
    unittest.main()
