"""Structural checks only; these are NOT an iOS hit-testing or E2E pass."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import json

APP = Path(__file__).resolve().parents[2]


class OnboardingShipGateContracts(unittest.TestCase):
    def test_gate_is_in_compiled_target_and_active_test_plan(self):
        project = (APP / 'aniccaios.xcodeproj/project.pbxproj').read_text()
        self.assertEqual(project.count('A1911001C0FFEE0000000001 /* OnboardingTapE2ETests.swift */'), 3)
        self.assertEqual(project.count('A1911001C0FFEE0000000002 /* OnboardingTapE2ETests.swift in Sources */'), 2)
        plan = json.loads((APP / 'aniccaios/OnboardingTap.xctestplan').read_text())
        self.assertEqual(['aniccaiosUITests'], [x['target']['name'] for x in plan['testTargets']])
        scheme = ET.parse(APP / 'aniccaios.xcodeproj/xcshareddata/xcschemes/aniccaios.xcscheme')
        self.assertIn('container:aniccaios/OnboardingTap.xctestplan',
                      [node.attrib['reference'] for node in scheme.findall('.//TestPlanReference')])
        self.assertIn('-testPlan OnboardingTap', (APP / 'scripts/onboarding-ship-gate.sh').read_text())

    def test_flow_uses_coordinates_without_long_press_or_retries(self):
        test = (APP / 'aniccaiosUITests/OnboardingTapE2ETests.swift').read_text()
        self.assertEqual(len(re.findall(r'func testFullOnboarding\w+\(', test)), 3)
        self.assertIn('coordinate(withNormalizedOffset:', test)
        for forbidden in ['press(forDuration:', 'sleep(', '--screenshot-', 'for _ in', 'while ', 'try?']:
            self.assertNotIn(forbidden, test)
        self.assertIn('continueAfterFailure = false', test)
        # Historical onboarding is a diagnostic; default must send immediately.
        ordinary = test.split("func testFreshInstallGoesToOneChatAndReceivesFirstReply()", 1)[1].split("func testFullOnboardingCenterTaps()", 1)[0]
        self.assertNotIn("-ANICCA_DIAGNOSTIC_INTAKE", ordinary)
        for marker in ["v13-s00-continue", "v13-consent-agree", "v13-chat-send", "v13-chat-reply"]:
            self.assertIn(marker, ordinary)
        after_reply = ordinary.split("v13-chat-reply", 1)[1]
        self.assertNotIn("XCTAttachment", after_reply)
        self.assertEqual([line.strip() for line in after_reply.splitlines() if "tap(" in line], [
            'tap(app.buttons["v13-voice-call"], x: 0.5, captureFailure: false)',
            'tap(app.navigationBars.buttons["Close"], x: 0.5, captureFailure: false)',
            'tap(app.buttons["v13-chat-add"], x: 0.5, captureFailure: false)',
        ])
        sheet = after_reply.split("v13-voice-call", 1)[1].split('buttons["Close"]', 1)[0]
        self.assertIn('v13-duet-sign-in', sheet)
        self.assertIn('XCTAssertTrue(signIn.isEnabled)', sheet)
        self.assertIn('XCTAssertTrue(signIn.isHittable)', sheet)
        for marker in ('v13-duet-live-start', 'v13-duet-live-stop', 'v13-duet-elapsed'):
            self.assertRegex(sheet, rf'XCTAssertFalse\(.*"{marker}".*\.exists\)')
        self.assertIn("-ANICCA_DIAGNOSTIC_INTAKE", test.split("private func completeOnboarding(", 1)[1])
        for marker in ['v13-s00-continue', 'v13-s01-input', 'v13-s01-continue', 'v13-s02-continue',
                       'Don’t Allow', 'v13-choice-', 'v13-scn-scn_', 'v13-s15-input', 'v13-s15-continue',
                       'paywall-entry-continue',
                       'paywall-plan-cta', 'paywall-close-button', 'v13-consent-agree', 'v13-chat-input']:
            self.assertIn(marker, test)

    def test_gate_drives_the_root_the_app_actually_shows(self):
        # The gate was red from 2026-12-05 because the app switched to V13Root
        # (anicca#9618) while the gate still drove the unreachable old flow.
        app_entry = (APP / 'aniccaios/aniccaiosApp.swift').read_text()
        self.assertIn('V13Root()', app_entry)
        test = (APP / 'aniccaiosUITests/OnboardingTapE2ETests.swift').read_text()
        sources = '\n'.join(p.read_text() for p in (APP / 'aniccaios').rglob('*.swift'))
        static_ids = set(re.findall(r'accessibilityIdentifier\("([^"\\]+)"\)', sources))
        static_ids |= set(re.findall(r'ctaID: "([^"]+)"', sources))
        # Only these exact absence checks may reference removed buttons.
        for absent in ('v13-comedy', 'AI comedian', 'Comedy Duo'):
            negative = f'XCTAssertFalse(app.buttons["{absent}"].exists)'
            self.assertIn(negative, test)
            test = test.replace(negative, '')
        used = set(re.findall(r'"((?:paywall|v13)-[a-z0-9-]+)"', test))
        used |= set(re.findall(r'app\.(?:buttons|textFields)\["([^"\\]+)"\]', test))
        step_ids = {u for u in used if re.fullmatch(r'v13-s\d{2}-(continue|input|skip)', u)}
        prefixes = {u for u in used if u.endswith('-')}
        for missing in sorted(used - static_ids - step_ids - prefixes):
            self.fail(f'gate uses an id the app does not define: {missing}')
        self.assertIn('String(format: "v13-s%02d-%@", state.step, role)', sources)
        self.assertIn('"v13-choice-\\(opt.id)"', sources)
        self.assertIn('"v13-scn-\\(key)-\\(opt.id)"', sources)

    def test_step_numbers_match_the_onboarding_order(self):
        config = (APP / 'aniccaios/V13/OnboardingConfig.swift').read_text()
        self.assertIn("return [welcomeStep]", config.split("static var diagnosticSteps:", 1)[0])
        body = config.split('static var diagnosticSteps:', 1)[1]
        order = ['welcome']
        for m in re.finditer(r'\.init\(kind: \.(\w+)(?:\((?:key|index): "?(\w+)"?)?|trait\("(\w)"', body):
            kind, key, trait = m.groups()
            order.append(f'scn_{trait}' if trait else (key if kind in ('input', 'choice') else kind))
        # v13-sNN in the gate is this index; reordering steps must update the gate.
        self.assertEqual(order, ['welcome', 'name', 'notification', 'age', 'gender', 'sleep', 'morning',
                                 'overwhelm', 'support', 'routine', 'scn_e', 'scn_a', 'scn_c', 'scn_n',
                                 'scn_o', 'goal', 'paywall'])
        test = (APP / 'aniccaiosUITests/OnboardingTapE2ETests.swift').read_text()
        for step, key in [(3, 'age'), (4, 'gender'), (5, 'sleepHours'), (6, 'morning'), (7, 'overwhelm'),
                          (8, 'support'), (9, 'routine')]:
            self.assertIn(f'choose(answers.{key}, step: {step},', test)
        options = set(re.findall(r'\.init\(id: "([^"]+)"', config))
        options |= {'18-24', '25-34', '35-44', '45-54', '55+'}
        for value in re.findall(r'(?:age|gender|sleepHours|morning|overwhelm|support|routine): "([^"]+)"', test):
            self.assertIn(value, options)

    def test_close_and_relaunch_assert_the_chat_home(self):
        test = (APP / 'aniccaiosUITests/OnboardingTapE2ETests.swift').read_text()
        chat = (APP / 'aniccaios/V13/ChatView.swift').read_text()
        identifiers = set(re.findall(r'accessibilityIdentifier\("([^"\n]+)"\)', chat))
        after_close = test.split('label: "Close"), x: 0.5)', 1)[1]
        arrival, relaunch = after_close.split('app.terminate()', 1)
        for stage in (arrival, relaunch):
            with self.subTest(stage='relaunch' if stage == relaunch else 'close'):
                targets = re.findall(
                    r'XCTAssertTrue\(app.descendants\(matching: \.any\)'
                    r'\.matching\(identifier: "([^"]+)"\)\.firstMatch'
                    r'\.waitForExistence\(timeout: 20\)', stage)
                self.assertEqual(targets, ['v13-chat-input'])
                self.assertTrue(set(targets) <= identifiers)
                self.assertIn('XCTAssertFalse(app.buttons["paywall-close-button"].exists)', stage)
                self.assertIn('XCTAssertFalse(app.buttons["v13-s00-continue"].exists)', stage)

    def test_primary_shape_is_inside_label_after_sizing(self):
        source = (APP / 'aniccaios/DesignSystem/Components/PrimaryButton.swift').read_text()
        label = source.split('} label: {', 1)[1].split('\n        }', 1)[0]
        self.assertIn('.contentShape(Rectangle())', label)
        self.assertLess(label.index('.frame(minHeight:'), label.index('.contentShape(Rectangle())'))

    def test_background_cannot_receive_input(self):
        source = (APP / 'aniccaios/DesignSystem/AppBackground.swift').read_text()
        self.assertIn('.allowsHitTesting(false)', source)

    def test_versions_are_consistent_across_targets(self):
        project = (APP / 'aniccaios.xcodeproj/project.pbxproj').read_text()
        self.assertEqual(set(re.findall(r'MARKETING_VERSION = ([^;]+);', project)), {'1.12.5'})
        self.assertEqual(set(re.findall(r'CURRENT_PROJECT_VERSION = ([^;]+);', project)), {'905'})

    def test_result_gate_rejects_missing_skipped_failed_or_empty_runs(self):
        verifier = APP / 'scripts/verify-onboarding-result.py'
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'summary.json'
            good = dict(totalTestCount=1, passedTests=1, failedTests=0, skippedTests=0, expectedFailures=0)
            cases = [(good, 0), ({}, 1),
                     (dict(good, totalTestCount=0, passedTests=0), 1),
                     (dict(good, passedTests=0, skippedTests=1), 1),
                     (dict(good, failedTests=1), 1),
                     (dict(good, expectedFailures=1), 1)]
            for summary, expected in cases:
                with self.subTest(summary=summary):
                    path.write_text(json.dumps(summary))
                    result = subprocess.run([sys.executable, str(verifier), str(path)],
                                            capture_output=True, text=True)
                    self.assertEqual(result.returncode, expected, result.stderr)



if __name__ == '__main__':
    unittest.main()
