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
