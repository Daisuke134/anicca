"""Offline checks for the CI-only Maestro artifact collector."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class Capture(unittest.TestCase):
    def test_startup_guard_keeps_every_localized_assertion(self):
        from collect_ios_intro import HEADINGS, render
        from six_intro import flow
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            render(root)
            for lang in HEADINGS:
                original = flow(lang)
                launch, checks = original.split("- extendedWaitUntil:", 1)
                actual = (root / f"{lang}.yaml").read_text()
                self.assertTrue(actual.startswith(launch))
                self.assertTrue(actual.endswith("- extendedWaitUntil:" + checks))
                guard = actual[len(launch):actual.index("- extendedWaitUntil:")]
                self.assertIn(r"visible: '^Sign in to Apple[ \u00a0]Account$'", guard)
                self.assertEqual(guard.count("tapOn:"), 1)
                self.assertIn('text: "Cancel"', guard)
                self.assertNotIn("optional:", guard)
                self.assertNotIn("v13-chat", actual)

    def test_partial_capture_preserves_only_named_images_and_safe_failure(self):
        import json
        from collect_ios_intro import collect
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "screens").mkdir()
            (root / "ja").mkdir()
            (root / "ja/ja-entry.png").write_bytes(b"image")
            (root / "ja/private.png").write_bytes(b"unexpected")
            bundle = root / "ja/2026-12-17_070224/ja"
            bundle.mkdir(parents=True)
            report = bundle / "commands.json"
            for kind, expected in [("tapOnElement", "tapOnElement"), ("private", "UNKNOWN")]:
                report.write_text(json.dumps([{"metadata": {"status": "FAILED"},
                                               "command": {kind: {"text": "private"}}}]))
                result = collect(root, "ja")
                self.assertEqual(result, {"screens": 1, "missing": ["welcome", "compare", "reminder"], "failed_command": 1, "kind": expected, "report": "readable"})
                self.assertEqual(list((root / "screens").iterdir()), [root / "screens/ja-entry.png"])
            report.write_text("incomplete")
            self.assertIsNone(collect(root, "ja")["failed_command"])
            for stage in ("welcome", "compare", "reminder"):
                (root / f"ja/ja-{stage}.png").write_bytes(b"image")
            self.assertEqual(collect(root, "ja")["screens"], 4)
            (root / "ja/nested").mkdir()
            (root / "ja/nested/ja-entry.png").write_bytes(b"duplicate")
            self.assertEqual(collect(root, "ja")["screens"], 3)

    def test_report_availability_is_independent_of_screenshot_count(self):
        from collect_ios_intro import collect
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "es"
            folder.mkdir()
            report = folder / "commands.json"
            self.assertEqual(collect(root, "es")["report"], "missing")
            for broken in ("{", "[]", "null", "[{}]", '[{"metadata":{"status":null}}]'):
                report.write_text(broken)
                self.assertEqual(collect(root, "es")["report"], "invalid")
            report.write_text('[{"metadata":{"status":"COMPLETED"}}]')
            self.assertEqual(collect(root, "es")["report"], "readable")
            (folder / "nested").mkdir()
            (folder / "nested/commands.json").write_text("[]")
            self.assertEqual(collect(root, "es")["report"], "ambiguous")

    def test_all_locales_must_complete(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "screens").mkdir()
            for lang in ("ja", "en", "fr", "es", "de", "pt-BR"):
                (root / lang).mkdir()
                (root / "screens" / f"{lang}.phase").write_text("complete\n")
                for stage in ("welcome", "entry", "compare", "reminder"):
                    (root / lang / f"{lang}-{stage}.png").write_bytes(b"fixture")
            cmd = [sys.executable, Path(__file__).with_name("collect_ios_intro.py"), root]
            subprocess.run(cmd, check=True)
            self.assertEqual(len(list((root / "screens").glob("*.png"))), 24)
            (root / "screens/es.phase").write_text("maestro\n")
            self.assertEqual(subprocess.run(cmd).returncode, 1)


    def test_workflow_allows_trusted_fix_and_feat_branches_within_anicca_repo(self):
        wf_path = Path(__file__).resolve().parents[1] / "workflows/ios-six-intro.yml"
        wf_text = wf_path.read_text(encoding="utf-8")
        self.assertIn("github.repository == 'Daisuke134/anicca'", wf_text)
        self.assertIn("startsWith(github.ref, 'refs/heads/fix/')", wf_text)
        self.assertIn("startsWith(github.ref, 'refs/heads/feat/')", wf_text)
        self.assertNotIn(
            "if: github.repository == 'Daisuke134/anicca' && github.ref == 'refs/heads/main'",
            wf_text,
        )

if __name__ == "__main__":
    unittest.main()
