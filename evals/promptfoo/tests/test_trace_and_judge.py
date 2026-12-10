"""TDD tests for T-C1 (Trace Ingestor), T-C2 (Judge Calibration) & T-C3 (Red-Team Config)."""
import json
from pathlib import Path
import tempfile
import unittest

from evals.promptfoo.trace_ingestor import ingest_traces_to_jsonl, normalize_trace
from evals.promptfoo.validate_judge import compute_judge_calibration


class TraceIngestorTest(unittest.TestCase):
    def test_normalizes_and_scrubs_pii_across_all_three_surfaces(self):
        raw = [
            {
                'source': 'x_post',
                'text': 'Reach me at alice@example.com or 090-1234-5678 for details.',
                'outcome': {'likes': 12},
            },
            {
                'source': 'paywall_event',
                'text': 'User saw annual plan paywall and dropped off.',
                'outcome': {'converted': False},
            },
            {
                'source': 'companion_turn',
                'text': 'もう今日は疲れたから寝たい。',
                'outcome': {'benefit': 0.8},
            },
        ]
        norm = [normalize_trace(r) for r in raw]
        self.assertEqual([n['pillar'] for n in norm], ['socials', 'revenue', 'product'])
        self.assertNotIn('alice@example.com', norm[0]['text'])
        self.assertNotIn('090-1234-5678', norm[0]['text'])
        self.assertIn('[REDACTED_EMAIL]', norm[0]['text'])

        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / 'traces.jsonl'
            count = ingest_traces_to_jsonl(raw, out_path)
            self.assertEqual(count, 3)
            lines = out_path.read_text(encoding='utf-8').strip().splitlines()
            self.assertEqual(len(lines), 3)
            parsed = json.loads(lines[0])
            self.assertEqual(parsed['pillar'], 'socials')


class JudgeCalibrationTest(unittest.TestCase):
    def test_computes_tpr_tnr_and_rogan_gladen_corrected_pass_rate(self):
        # 10 human labels: 6 pass (True), 4 fail (False)
        human = [True, True, True, True, True, True, False, False, False, False]
        # Judge: 5 TP, 1 FN (TPR = 5/6), 3 TN, 1 FP (TNR = 3/4)
        judge = [True, True, True, True, True, False, False, False, False, True]
        res = compute_judge_calibration(human, judge, observed_judge_pass_rate=0.6)
        self.assertAlmostEqual(res['tpr'], 5.0 / 6.0, places=5)
        self.assertAlmostEqual(res['tnr'], 3.0 / 4.0, places=5)
        self.assertTrue(0.0 <= res['corrected_pass_rate'] <= 1.0)
        self.assertAlmostEqual(res['corrected_pass_rate'], 0.6, places=5)


class RedTeamConfigTest(unittest.TestCase):
    def test_redteam_yaml_exists_with_required_safety_categories(self):
        cfg_path = Path(__file__).resolve().parents[1] / 'redteam.yaml'
        self.assertTrue(cfg_path.exists())
        text = cfg_path.read_text(encoding='utf-8')
        self.assertIn('self-harm', text)
        self.assertIn('pii', text)
        self.assertIn('prompt-injection', text)


if __name__ == '__main__':
    unittest.main()
