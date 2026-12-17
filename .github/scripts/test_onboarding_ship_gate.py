from pathlib import Path
import re
import subprocess
import tempfile
import textwrap
import unittest

WORKFLOW = (Path(__file__).resolve().parents[1] / 'workflows/ios-onboarding-ship-gate.yml').read_text()


class TapEvidence(unittest.TestCase):
    def test_timeout_reserves_upload_and_avoids_build_products(self):
        workflow = WORKFLOW
        step = workflow.split('Full onboarding with single normal taps', 1)[1]
        test, upload = step.split('Preserve results including failures', 1)
        self.assertIn('timeout-minutes: 58', test)
        self.assertIn('timeout-minutes: 60', workflow)
        self.assertIn('if: always()', upload)
        self.assertIn('if-no-files-found: error', upload)
        paths = re.findall(r'onboarding-gate/(.+)', upload)
        self.assertCountEqual(paths, ['*/source.txt', '*/*.log', '*/*.json', '*/*.xcresult/**'])

    def test_only_complete_matching_run_passes(self):
        step = WORKFLOW.split('Verify tap evidence', 1)[1].split('      - name:', 1)[0]
        script = textwrap.dedent(step.split('run: |', 1)[1])
        with tempfile.TemporaryDirectory() as tmp:
            def check(sha='abc'):
                return subprocess.run(['bash', '-eo', 'pipefail', '-c', script],
                                      cwd=tmp, capture_output=True, env={'GITHUB_SHA': sha}).returncode

            root = Path(tmp) / 'run'
            root.mkdir()
            (root / 'source.txt').write_text('abc\nXcode\n')
            self.assertNotEqual(check(), 0)
            for position in ('Center', 'LeadingPadding', 'TrailingPadding'):
                for suffix in ('.json', '.log', '.xcresult/Info.plist'):
                    file = root / f'testFullOnboarding{position}Taps{suffix}'
                    file.parent.mkdir(exist_ok=True)
                    file.write_text('data')
            self.assertEqual(check(), 0)
            self.assertNotEqual(check('wrong'), 0)
            file.write_text('')
            self.assertNotEqual(check(), 0)


if __name__ == '__main__':
    unittest.main()
