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
        self.assertIn('test_trace_and_judge.py', steps_text)


if __name__ == '__main__':
    unittest.main()
