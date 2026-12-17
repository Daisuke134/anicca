from copy import deepcopy
import unittest
from unittest.mock import patch

from models.manager.eval import langfuse_live_bridge as bridge


class LangfuseBridgeGateTest(unittest.TestCase):
    def batch(self, *, synthetic=False):
        fixture = {
            'person_id': 'fixture-person', 'case_id': 'fixture-case',
            'decision_point_at': 1800.0, 'surface': 'chat',
            'policy_version': 'opaque-unreviewed-metadata',
            'backend': 'prior', 'outcome_status': 'responded_in_window',
            'is_synthetic': synthetic, 'chosen_action_id': 'private-fixture-action',
            'participant_benefit': 0.72, 'treatment_assigned': True,
            'assigned_probability': 0.5,
        }
        with patch.object(bridge, 'export_journal_cases', return_value={'cases': [fixture]}):
            return bridge.build_decision_otlp_batch('fixture', now=1801)

    def send(self, batch):
        return bridge.post_otlp_traces(batch, langfuse_host='https://collector.example.test',
                                       public_key='fixture-public', secret_key='fixture-secret')

    def test_trace_exports_technical_fields_only(self):
        spans = self.batch()['resourceSpans'][0]['scopeSpans'][0]['spans']
        keys = {item['key'] for item in spans[0]['attributes']}
        self.assertEqual(keys, {
            'langfuse.observation.type', 'langfuse.trace.metadata.surface',
            'langfuse.trace.metadata.is_synthetic', 'gen_ai.request.model',
        })

    def test_export_rejects_synthetic_and_arbitrary_metadata_before_request(self):
        altered = deepcopy(self.batch())
        altered['resourceSpans'][0]['scopeSpans'][0]['spans'][0]['attributes'].append(
            {'key': 'user.email', 'value': {'stringValue': 'fixture@example.test'}}
        )
        with patch.object(bridge, '_http_post_json') as post:
            for fixture in [self.batch(synthetic=True), altered]:
                with self.subTest(fixture=fixture):
                    with self.assertRaises(ValueError):
                        self.send(fixture)
            post.assert_not_called()

    def test_export_sends_langfuse_v4_header_and_rejects_partial_success(self):
        with patch.object(bridge, '_http_post_json',
                          return_value={'partialSuccess': {'rejectedSpans': '1'}}) as post:
            with self.assertRaises(RuntimeError):
                self.send(self.batch())
            self.assertEqual(post.call_args.kwargs['headers']['x-langfuse-ingestion-version'], '4')

    def test_rubric_cannot_write_a_real_participant_outcome(self):
        with patch.object(bridge, '_http_post_json') as post:
            with self.assertRaises(ValueError):
                bridge.record_human_annotation(
                    trace_id='1' * 32, case_id='fixture-case', delivery_id=None, owner='fixture-owner',
                    score_name='participant_benefit', score_value=0.8,
                    manager_base_url='https://manager.example.test',
                    langfuse_host='https://collector.example.test',
                    public_key='fixture-public', secret_key='fixture-secret',
                )
            post.assert_not_called()

    def test_readout_reports_actual_synthetic_exclusion_key(self):
        with patch.object(bridge, 'count_journal') as count, patch.object(
            bridge, 'export_journal_cases', return_value={
                'cases': [], 'counts': {'excluded_synthetic': 3},
            }
        ):
            count.return_value.as_dict.return_value = {}
            result = bridge.build_step4_readout(journal_path='fixture', now=100)
        self.assertEqual(result['synthetic_rows_excluded'], 3)
