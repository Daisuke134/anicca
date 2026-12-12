import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from cost_telemetry import TaskCost, weekly_summary
from langfuse_cost_otlp import build_otlp


class CostTest(unittest.TestCase):
    def test_mock_usage_weekly_and_safe_export(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'cost.jsonl'
            with patch.dict('os.environ', EVAL_COST_DATA_CLASS='nonproduction', EVAL_COST_LEDGER=str(p),
                            EVAL_COST_RELEASE_SHA='c' * 40):
                win = TaskCost('managerbench', 'test')
                win.record('mock', {'usage': {'prompt_tokens': 3, 'completion_tokens': 7, 'cost': '0.01'},
                                    'choices': ['DO NOT EXPORT']})
                win.record('mock', {'usage': {'cost': '0.02'}})
                win.finish(True)
                fail = TaskCost('managerbench', 'test')
                fail.record('mock', {'usage': {'cost': '0.008'}})
                fail.finish(False)
                unknown = TaskCost('agent-loop', 'test')
                unknown.record('mock')
                unknown.finish(False)
            self.assertEqual(p.stat().st_mode & 0o777, 0o600)
            self.assertNotIn('DO NOT EXPORT', p.read_text())
            recs = [json.loads(line) for line in p.read_text().splitlines()]
            buckets = {(s, o): v for (_, s, o), v in weekly_summary(recs).items()}
            self.assertEqual(buckets['managerbench', 'success']['usd_per_task'], '0.03')
            self.assertEqual(buckets['managerbench', 'failed']['usd_per_task'], '0.008')
            self.assertIsNone(buckets['agent-loop', 'failed']['usd_per_task'])
            data = build_otlp(recs)['resourceSpans'][0]['scopeSpans'][0]['spans']
            self.assertEqual(len(data), 7)
            self.assertNotIn('DO NOT EXPORT', json.dumps(data))
            self.assertNotIn('cost_details', json.dumps(data[-1]))
            with self.assertRaises(ValueError):
                build_otlp([dict(recs[0], data_class='production')])

    def test_no_local_write_without_explicit_opt_in(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'cost.jsonl'
            with patch.dict('os.environ', EVAL_COST_DATA_CLASS='production', EVAL_COST_LEDGER=str(p)):
                TaskCost('comedy', 'test').finish(True)
            self.assertFalse(p.exists())
