"""Check the opt-in real-app flow. Never submit the ordinary chat or purchase."""
from pathlib import Path
import re
import subprocess
import sys
import unittest


IOS = Path(__file__).resolve().parents[4] / 'apps/mobile/anicca-ios'
FLOWS = IOS / 'maestro/v13-live-capture'


class TestFutureCapture(unittest.TestCase):
    def test_entry_and_recovery(self):
        prefix = (FLOWS / 'capture.yaml').read_text()
        before = prefix.split('- takeScreenshot: 15-chat-landing')[0]
        source = subprocess.check_output([sys.executable, str(FLOWS/'prepare-future.py')], text=True)
        self.assertTrue(source.startswith(before))
        self.assertEqual(source.count('v13-consent-agree'), 1)
        self.assertNotIn('v13-chat-send',source)
        self.assertNotIn('v13-iv-open',source)
        self.assertEqual(source.count('launchApp:'),1)
        self.assertEqual(source.count('---'),1)
        self.assertNotIn('paywall-mock',source)
        tail = source[len(before):]
        self.assertEqual(tail.count('inputText:'), 2)
        self.assertEqual(tail.count('tapOn: { id: "v13-future-preview"'), 1)
        self.assertNotIn('optional:',tail)
        self.assertNotIn('point:',tail)
        self.assertNotIn('v13-future-error',tail)
        swift = (IOS/'aniccaios/V13/FutureSimulationView.swift').read_text()
        for name in set(re.findall(r'"(v13-future-[\w-]+)"',tail)):
            self.assertIn('"'+name+'"',swift)
        self.assertIn('v13-future-alternative',tail)
        self.assertIn('v13-future-story',tail)
        self.assertIn('v13-future-swap',tail)
        self.assertIn('v13-future-current',tail)
        self.assertIn('v13-future-other',tail)
        self.assertIn('v13-future-edit',tail)
        self.assertTrue(tail.rstrip().endswith('takeScreenshot: future-05-edit'))

    def test_japanese_keyboard_does_not_block_comparison(self):
        tail = (FLOWS / 'future-comparison.yaml').read_text()
        self.assertNotIn('hideKeyboard', tail)
        for field, phrase in [('routine', '夜は寝る前にスマホで動画を見る'),
                              ('alternative', '夜はスマホを机に置いて本を読む')]:
            typed = tail.index(f'inputText: "{phrase}"')
            proof = tail.index('assertVisible: { id: "v13-future-' + field + '", text: "' + phrase + '" }')
            self.assertLess(typed, proof)
            self.assertLess(proof, tail.index('- swipe:'))
        self.assertLess(tail.index('- swipe:'), tail.index('takeScreenshot: future-01-input'))
        self.assertIn('id: "v13-future-preview", text: "30日後の暮らしを比べる"', tail)

    def test_edit_control_stays_above_scroll_content_and_preserves_draft(self):
        # Run 49551354267: Edit was tappable at (67,787) inside Home's bounds.
        swift = (IOS/'aniccaios/V13/FutureSimulationView.swift').read_text()
        screen = swift.split('private struct FutureRoutineEditor: View')[1]
        self.assertLess(screen.index('"v13-future-edit"'), screen.index('ScrollView {'))
        self.assertEqual(screen.count('"v13-future-edit"'), 1)
        tail = (FLOWS/'future-comparison.yaml').read_text().split('- tapOn: { id: "v13-future-edit" }')[1]
        for field, phrase in [('routine','夜は寝る前にスマホで動画を見る'),
                              ('alternative','夜はスマホを机に置いて本を読む')]:
            self.assertIn(f'assertVisible: {{ id: "v13-future-{field}", text: "{phrase}" }}',tail)
        self.assertNotIn('inputText:',tail)
