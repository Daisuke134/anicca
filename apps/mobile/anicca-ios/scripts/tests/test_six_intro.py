import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from six_intro import flow


class SixIntro(unittest.TestCase):
    def test_capture_scope(self):
        for lang, start in zip(('ja', 'en', 'es', 'fr', 'de', 'pt-BR'),
                               ('はじめる', 'Get started', 'Empezar', 'Commencer', 'Los geht’s', 'Começar')):
            with self.subTest(lang=lang):
                text = flow(lang)
                self.assertIn(f'ANICCA_LANG: {lang}', text)
                self.assertIn('    permissions: { all: deny }', text)
                self.assertIn('      uiTesting: "true"', text)
                self.assertIn('      UITESTING: "true"', text)
                self.assertIn(start, text)
                self.assertIn('v13-s02-skip', text)
                self.assertIn('v13-s15-continue', text)
                self.assertNotIn('Daisuke', text)
                self.assertNotIn('v13-consent', text)
                taps = re.findall(r'- tapOn:\n    id: "([^"]+)"', text)
                self.assertEqual(taps[-2:], ['paywall-entry-continue', 'paywall-compare-continue'])
                self.assertNotIn('paywall-reminder-continue', taps)
                self.assertEqual(text.count('- takeScreenshot:'), 4)
                for stage in ('welcome', 'entry', 'compare', 'reminder'):
                    self.assertIn(f'- takeScreenshot: {lang}-{stage}', text)
                for day in (1, 2):
                    self.assertIn(f'paywall-reminder-{day}', text)
                self.assertTrue(text.rstrip().endswith(f'{lang}-reminder'))

    def test_partial_capture_preserves_only_named_images_and_safe_failure(self):
        import json
        import tempfile
        from six_intro import collect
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
                self.assertEqual(result, {"screens": 1, "failed_command": 1, "kind": expected})
                self.assertEqual(list((root / "screens").iterdir()), [root / "screens/ja-entry.png"])
            report.write_text("incomplete")
            self.assertIsNone(collect(root, "ja")["failed_command"])
            for stage in ("welcome", "compare", "reminder"):
                (root / f"ja/ja-{stage}.png").write_bytes(b"image")
            self.assertEqual(collect(root, "ja")["screens"], 4)
            (root / "ja/nested").mkdir()
            (root / "ja/nested/ja-entry.png").write_bytes(b"duplicate")
            self.assertEqual(collect(root, "ja")["screens"], 3)
