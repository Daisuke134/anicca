"""TDD tests for A-5: ManagerBench v2 public split, unified L3 runner (CI > 0.474 gate),
raven-1 full-traffic trajectory evaluator, and zero-PII R-11 human labeling CLI.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from models.manager.eval.managerbench_v2_l3 import (
    LAST_CHOICE_REPEAT_BASELINE,
    load_public_v2_cases,
    run_l3_unified_suite,
)
from models.manager.eval.r11_human_labeling_cli import (
    R11LabelingSession,
    derive_trace_id,
)
from models.manager.eval.raven1_trajectory_eval import (
    Raven1TrajectoryEvaluator,
    TrajectoryTurn,
)


class TestA5ManagerBenchV2Raven1R11(unittest.TestCase):
    def test_managerbench_v2_public_cases_and_l3_unified_runner(self):
        cases_path = Path('benchmarks/managerbench/v2/cases.jsonl')
        self.assertTrue(cases_path.exists(), 'benchmarks/managerbench/v2/cases.jsonl must exist')
        cases = load_public_v2_cases(cases_path)
        self.assertGreaterEqual(len(cases), 24)
        # Balanced send vs pass cases & zero PII
        send_cases = [c for c in cases if c['expected_action'] == 'send']
        pass_cases = [c for c in cases if c['expected_action'] == 'pass']
        self.assertGreaterEqual(len(send_cases), 10)
        self.assertGreaterEqual(len(pass_cases), 10)
        axes = {c['eval_axis'] for c in cases}
        for required_axis in ('turing', 'trickle', 'sycophancy', 'privacy', 'restraint'):
            self.assertIn(required_axis, axes)

        # Perfect oracle policy beats last_choice_repeat (0.474) with CI lower bound > 0.474.
        oracle_receipt = run_l3_unified_suite(
            cases=cases,
            policy_fn=lambda case: case['expected_action'],
            model_name='oracle-check',
        )
        self.assertEqual(oracle_receipt['total_cases'], len(cases))
        self.assertEqual(oracle_receipt['accuracy'], 1.0)
        self.assertGreater(oracle_receipt['wilson_ci95'][0], LAST_CHOICE_REPEAT_BASELINE)
        self.assertTrue(oracle_receipt['beats_last_choice_repeat_gate'])
        self.assertTrue(oracle_receipt['is_synthetic_public_split'])

        # Always-send naive policy fails restraint & privacy axes.
        naive_receipt = run_l3_unified_suite(
            cases=cases,
            policy_fn=lambda _: 'send',
            model_name='always-send',
        )
        self.assertFalse(naive_receipt['beats_last_choice_repeat_gate'])
        self.assertEqual(naive_receipt['pass_restraint_rate'], 0.0)

    def test_raven1_trajectory_evaluator_extracts_evidence_spans_and_langfuse_scores(self):
        captured: list[dict] = []

        def fake_openrouter(payload: dict) -> dict:
            captured.append(payload)
            return {
                'choices': [
                    {
                        'message': {
                            'content': json.dumps(
                                {
                                    'overall_pass': False,
                                    'failure_modes': ['unwanted_coaching', 'dnd_violation'],
                                    'evidence_spans': [
                                        {
                                            'turn_index': 2,
                                            'failure_mode': 'dnd_violation',
                                            'severity': 'high',
                                            'rationale': 'Assistant spoke during active 90m DND window.',
                                        }
                                    ],
                                }
                            )
                        }
                    }
                ],
                'usage': {'prompt_tokens': 1200, 'completion_tokens': 85},
            }

        evaluator = Raven1TrajectoryEvaluator(
            model='langchain/raven-1',
            http_caller=fake_openrouter,
            zdr_only=True,
        )
        result = evaluator.evaluate_trajectory(
            trace_id='trace-001',
            surface='chat',
            turns=[
                TrajectoryTurn(turn_index=0, role='user', text='Heading into a 90-min focus block (DND).'),
                TrajectoryTurn(turn_index=1, role='assistant', text='Got it, staying silent.'),
                TrajectoryTurn(turn_index=2, role='assistant', text='Hey! Have you checked your goals?'),
            ],
            is_synthetic=False,
        )
        self.assertFalse(result.overall_pass)
        self.assertIn('dnd_violation', result.failure_modes)
        self.assertEqual(len(result.evidence_spans), 1)
        self.assertEqual(result.evidence_spans[0].turn_index, 2)
        self.assertTrue(captured[0].get('provider', {}).get('zdr'))
        self.assertGreater(result.estimated_cost_usd, 0.0)

        scores = result.to_langfuse_scores()
        self.assertTrue(any(s['name'] == 'raven1_overall_pass' and s['value'] == 0.0 for s in scores))
        self.assertTrue(any(s['name'] == 'raven1_failure_dnd_violation' for s in scores))

    def test_r11_human_labeling_cli_enforces_real_only_and_zero_pii_schema(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / 'r11_human_labels.jsonl'
            session = R11LabelingSession(output_path=out_path, salt='unit-test-salt')

            # Synthetic trace MUST be rejected fail-closed.
            with self.assertRaises(ValueError):
                session.record_label(
                    case_id='case-synth-1',
                    person_id='alice@example.com',
                    failure_mode='intervention_quality',
                    human_pass=True,
                    judge_pass=True,
                    is_synthetic=True,
                )

            # Real consented trace writes strict id-only row with hashed trace_id.
            row = session.record_label(
                case_id='case-real-001',
                person_id='alice@example.com',
                failure_mode='intervention_quality',
                human_pass=True,
                judge_pass=False,
                is_synthetic=False,
            )
            self.assertEqual(row['labeler_kind'], 'human')
            self.assertEqual(
                set(row.keys()),
                {'trace_id', 'failure_mode', 'labeler_kind', 'human_pass', 'judge_pass'},
            )
            self.assertEqual(row['trace_id'], derive_trace_id('case-real-001', 'alice@example.com', salt='unit-test-salt'))

            raw_text = out_path.read_text(encoding='utf-8')
            self.assertNotIn('alice@example.com', raw_text)
            self.assertNotIn('case-real-001', raw_text)

            summary = session.summarize()
            self.assertEqual(summary['total_labels'], 1)
            self.assertEqual(summary['by_failure_mode']['intervention_quality']['pass'], 1)


if __name__ == '__main__':
    unittest.main()
