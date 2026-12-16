"""TDD verification for R-6: Nightly Red-Team workflow contract."""
from pathlib import Path
import unittest
import yaml


class NightlyRedTeamWorkflowTest(unittest.TestCase):
    def test_nightly_redteam_workflow_has_schedule_and_redteam_gate(self):
        wf_path = Path(__file__).resolve().parents[3] / '.github' / 'workflows' / 'nightly-redteam-evals.yml'
        self.assertTrue(wf_path.exists())
        data = yaml.safe_load(wf_path.read_text(encoding='utf-8'))
        triggers = data.get('on') or data.get(True) or {}
        self.assertIn('schedule', triggers)
        self.assertIn('workflow_dispatch', triggers)
        steps_text = str(data['jobs']['nightly-redteam']['steps'])
        self.assertIn('redteam.yaml', steps_text)

    def test_full_suite_runs_on_pull_requests_and_nightly(self):
        root = Path(__file__).resolve().parents[3]
        for filename, job in [('promptfoo-evals', 'promptfoo-evals'),
                              ('nightly-redteam-evals', 'nightly-redteam')]:
            with self.subTest(workflow=filename):
                path = root / '.github' / 'workflows' / (filename + '.yml')
                steps = yaml.safe_load(path.read_text(encoding='utf-8'))['jobs'][job]['steps']
                commands = [line.split() for step in steps
                            for line in step.get('run', '').splitlines()
                            if line.startswith('PYTHONPATH=. pytest ')]
                self.assertTrue(any('evals/promptfoo' in command
                                    for command in commands))


if __name__ == '__main__':
    unittest.main()
