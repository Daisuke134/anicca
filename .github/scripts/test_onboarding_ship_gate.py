import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import textwrap
import unittest

REPO = Path(__file__).resolve().parents[2]
WORKFLOW = (REPO / '.github/workflows/ios-onboarding-ship-gate.yml').read_text()
CASES = ['testFreshInstallOpensTheElderWithoutChat',
         'testFullOnboardingCenterTaps', 'testFullOnboardingLeadingPaddingTaps',
         'testFullOnboardingTrailingPaddingTaps']


class TapEvidence(unittest.TestCase):
    def test_taps_match_the_shipping_driver_and_swift_target(self):
        app = REPO / 'apps/mobile/anicca-ios'
        driver = (app / 'scripts/onboarding-ship-gate.sh').read_text()
        swift = (app / 'aniccaiosUITests/OnboardingTapE2ETests.swift').read_text()
        self.assertEqual(driver.split('for test_case in ', 1)[1].split('; do', 1)[0].split(), CASES)
        for case in CASES:
            self.assertIn(f'func {case}()', swift)
        self.assertNotIn('first real chat reply', driver)

    def test_intel_is_opt_in_and_runner_architecture_is_reported(self):
        self.assertRegex(WORKFLOW, r'workflow_dispatch:\s+inputs:\s+use_intel:\s+[^\n]+\s+type: boolean\s+default: false')
        self.assertIn("runs-on: ${{ inputs.use_intel && 'macos-15-intel' || 'macos-15' }}", WORKFLOW)

    def test_timeout_reserves_upload_and_avoids_build_products(self):
        step = WORKFLOW.split('Full onboarding with single normal taps', 1)[1]
        test, upload = step.split('Preserve results including failures', 1)
        self.assertIn('timeout-minutes: 58', test)
        self.assertIn('timeout-minutes: 60', WORKFLOW)
        self.assertIn('always()', upload)
        self.assertIn('if-no-files-found: error', upload)
        self.assertNotIn('continue-on-error', WORKFLOW)
        self.assertEqual(upload.split('path: ')[1].strip(), '${{ steps.evidence.outputs.path }}')

    def test_stale_run_cannot_enable_upload(self):
        step = WORKFLOW.split('Full onboarding with single normal taps', 1)[1].split('      - name:', 1)[0]
        driver = textwrap.dedent(step.split('run: |', 1)[1])
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'build/onboarding-gate').mkdir(parents=True)
            result = subprocess.run(['bash', '-eo', 'pipefail', '-c', driver], cwd=tmp,
                                    env=dict(os.environ, GITHUB_OUTPUT=tmp+'/out'))
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse((Path(tmp) / 'out').exists())

    def test_only_complete_matching_run_passes(self):
        step = WORKFLOW.split('Record onboarding evidence', 1)[1].split('      - name:', 1)[0]
        script = textwrap.dedent(step.split('run: |', 1)[1])
        for scenario in ('ok', 'wrong', 'multiple', 'partial', 'empty', 'skip', 'symlink'):
            with self.subTest(scenario=scenario), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / 'scripts').symlink_to(REPO / 'apps/mobile/anicca-ios/scripts')
                run = root / 'build/onboarding-gate/run'
                run.mkdir(parents=True)
                if scenario == 'multiple':
                    (run.parent / 'other').mkdir()
                (run / 'source.txt').write_text('abc\nprivate')
                (run / 'DerivedData').mkdir()
                (run / 'DerivedData/bad.json').write_text('private')
                (run / 'extra.log').write_text('private')
                data = json.dumps(dict(totalTestCount=1, passedTests=1, failedTests=0,
                                       expectedFailures=0, skippedTests=int(scenario == 'skip'), note='private'))
                for case in CASES:
                    if case == CASES[0] and scenario == 'partial':
                        continue
                    (run / (case + '.log')).write_text('private')
                    (run / (case + '.json')).write_text(data)
                    bundle = run / (case + '.xcresult')
                    bundle.mkdir()
                    (bundle / 'Info.plist').write_text('' if scenario == 'empty' else 'private')
                    if scenario == 'symlink':
                        (bundle / 'link').symlink_to(run / 'DerivedData')
                env = dict(os.environ, GITHUB_SHA='wrong' if scenario == 'wrong' else 'abc',
                           GITHUB_RUN_ID='1', GITHUB_RUN_ATTEMPT='2', GATE_OUTCOME='success', RUNNER_ARCH='X64',
                           RUNNER_TEMP=tmp, GITHUB_STEP_SUMMARY=tmp+'/summary', GITHUB_OUTPUT=tmp+'/out')
                result = subprocess.run(['bash', '-eo', 'pipefail', '-c', script],
                                        cwd=tmp, capture_output=True, text=True, env=env)
                self.assertEqual(result.returncode == 0, scenario == 'ok', result.stderr)
                summary = (root / 'summary').read_text()
                self.assertNotIn('private', summary + result.stdout + result.stderr)
                if scenario in ('wrong', 'multiple'):
                    self.assertFalse((root / 'out').exists())
                if scenario in ('ok', 'partial'):
                    self.assertIn('X64', summary)
                    path = Path((root / 'out').read_text().strip().split('=', 1)[1])
                    self.assertEqual(len(list(path.iterdir())), 13 if scenario == 'ok' else 10)
                    self.assertNotIn('DerivedData', [p.name for p in path.iterdir()])
                    self.assertIn(hashlib.sha256(data.encode()).hexdigest(), summary)
                    self.assertTrue(all(case in summary and case in result.stdout for case in CASES))


if __name__ == '__main__':
    unittest.main()
