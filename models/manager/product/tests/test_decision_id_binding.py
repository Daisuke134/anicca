"""TDD tests for P1 1-to-1 Decision-ID -> Delivery -> Open -> Action/Relief Binding Audit."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from models.manager.product.decision_records import audit_id_binding_join_rate, ingest


def _decision_body(
    record_id: str,
    case_id: str,
    *,
    treatment_assigned: bool = True,
    is_synthetic: bool = False,
    decision_point_at: float = 1700000000.0,
) -> dict:
    return {
        'record_id': record_id,
        'record': {
            'schema_version': 'v2',
            'case_id': case_id,
            'surface': 'push',
            'decision_point_at': decision_point_at,
            'available': True,
            'consent': {
                'simulation': True,
                'research_data': True,
                'consent_version': 'v1',
            },
            'personal_history': {
                'persona_version': 'p1',
                'history_hash': 'h' * 16,
                'prior_turns_count': 2,
            },
            'treatment_assigned': treatment_assigned,
            'delivery_id': f'del-{case_id}' if treatment_assigned else None,
            'policy_mode': 'stochastic',
            'assigned_probability': 0.5,
            'candidate_ids': ['nudge_a', 'no_send'],
            'candidate_probabilities': {'nudge_a': 0.5, 'no_send': 0.5},
            'chosen_action_id': 'nudge_a' if treatment_assigned else 'no_send',
            'intervention_type': 'push_nudge',
            'policy_version': 'manager-v2',
            'backend': 'manager-v1',
            'fallback': False,
            'is_synthetic': is_synthetic,
        },
    }


def _event_body(
    record_id: str,
    case_id: str,
    event: str,
    observed_at: float,
    *,
    benefit_score: float | None = None,
    is_synthetic: bool = False,
) -> dict:
    rec = {
        'schema_version': 'v2',
        'case_id': case_id,
        'event': event,
        'observed_at': observed_at,
        'delivery_id': f'del-{case_id}',
    }
    if event == 'benefit_check':
        rec['is_synthetic'] = is_synthetic
        rec['benefit_score'] = benefit_score
    return {'record_id': record_id, 'record': rec}


class TestDecisionIdBinding(unittest.TestCase):
    def test_clean_binding_separates_treated_control_synthetic_and_revoked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            j = Path(tmp) / 'journal.jsonl'
            t0 = 1700000000.0
            # Treated real case -> delivered, opened, completed_step in 24h window
            ingest(j, 'u1', _decision_body('a' * 64, 'c1', treatment_assigned=True, is_synthetic=False, decision_point_at=t0))
            ingest(j, 'u1', _event_body('b' * 64, 'c1', 'notification_delivered', t0 + 10))
            ingest(j, 'u1', _event_body('c' * 64, 'c1', 'notification_opened', t0 + 60))
            ingest(j, 'u1', _event_body('d' * 64, 'c1', 'completed_step', t0 + 300))

            # No-send control real case -> benefit_check >= 0.6
            ingest(j, 'u2', _decision_body('e' * 64, 'c2', treatment_assigned=False, is_synthetic=False, decision_point_at=t0))
            ingest(j, 'u2', _event_body('f' * 64, 'c2', 'benefit_check', t0 + 3600, benefit_score=0.8, is_synthetic=False))

            # Synthetic decision -> must be excluded
            ingest(j, 'u3', _decision_body('1' * 64, 'c3', treatment_assigned=True, is_synthetic=True, decision_point_at=t0))

            # Revoked real case -> must be excluded
            ingest(j, 'u4', _decision_body('2' * 64, 'c4', treatment_assigned=True, is_synthetic=False, decision_point_at=t0))
            ingest(j, 'u4', _event_body('3' * 64, 'c4', 'consent_revoked', t0 + 100))

            report = audit_id_binding_join_rate(j, min_delivery_binding_rate=0.9, max_orphan_event_rate=0.05)
            self.assertTrue(report['passed'])
            self.assertEqual(report['treated_decisions'], 1)
            self.assertEqual(report['no_send_control_decisions'], 1)
            self.assertEqual(report['delivered_count'], 1)
            self.assertEqual(report['opened_count'], 1)
            self.assertEqual(report['action_or_relief_count'], 1)
            self.assertEqual(report['no_send_action_or_relief_count'], 1)
            self.assertEqual(report['delivery_binding_rate'], 1.0)
            self.assertEqual(report['orphan_events'], 0)
            self.assertEqual(report['synthetic_excluded'], 1)
            self.assertEqual(report['revoked_excluded'], 1)

    def test_delivery_matches_surface_and_optional_delivery_id(self) -> None:
        for surface, event, delivery_id, expected in (
            ('chat', 'shown', 'del-c1', 1),
            ('chat', 'shown', None, 1),
            ('chat', 'shown', 'del-other', 0),
            ('chat', 'notification_delivered', 'del-c1', 0),
            ('push', 'shown', 'del-c1', 0),
            ('push', 'notification_delivered', 'del-other', 0),
            ('push', 'notification_delivered', None, 1),
        ):
            with self.subTest(surface=surface, event=event, delivery_id=delivery_id), tempfile.TemporaryDirectory() as tmp:
                journal = Path(tmp) / 'journal.jsonl'
                decision = _decision_body('a' * 64, 'c1')
                decision['record']['surface'] = surface
                ingest(journal, 'u1', decision)
                for i, rid in enumerate(('b', 'c')):
                    body = _event_body(rid * 64, 'c1', event, 1700000010.0 + i)
                    if delivery_id is None:
                        body['record'].pop('delivery_id')
                    else:
                        body['record']['delivery_id'] = delivery_id
                    ingest(journal, 'u1', body)

                report = audit_id_binding_join_rate(journal, min_delivery_binding_rate=0.9)
                self.assertEqual(report['delivered_count'], expected)
                self.assertEqual(report['passed'], bool(expected))
                self.assertEqual(report['opened_count'], 0)
                self.assertEqual(report['action_or_relief_count'], 0)

    def test_declined_cases_and_their_events_stay_out_of_binding_and_orphan_rates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            journal = Path(tmp) / 'journal.jsonl'
            t = 1700000010.0
            for rid, case, sent in (('a', 'declined', True), ('b', 'control', False)):
                body = _decision_body(rid * 64, case, treatment_assigned=sent)
                body['record']['consent']['research_data'] = False
                ingest(journal, 'u1', body)
            ingest(journal, 'u1', _event_body('c' * 64, 'declined', 'notification_delivered', t))
            ingest(journal, 'u1', _event_body('d' * 64, 'declined', 'notification_opened', t))
            ingest(journal, 'u1', _event_body('e' * 64, 'control', 'completed_step', t))
            ingest(journal, 'u1', _decision_body('f' * 64, 'allowed'))
            ingest(journal, 'u1', _event_body('1' * 64, 'allowed', 'notification_delivered', t))
            ingest(journal, 'u1', _event_body('2' * 64, 'unknown', 'app_opened', t))

            report = audit_id_binding_join_rate(journal)
            self.assertEqual(report['treated_decisions'], 1)
            self.assertEqual(report['delivered_count'], 1)
            self.assertEqual(report['opened_count'], 0)
            self.assertEqual(report['no_send_control_decisions'], 0)
            self.assertEqual(report['no_send_action_or_relief_count'], 0)
            self.assertEqual(report['orphan_events'], 1)
            self.assertEqual(report['orphan_event_rate'], 0.5)
            self.assertEqual(report['excluded_no_consent'], 2)

    def test_synthetic_case_callback_is_not_an_orphan_and_bad_flags_are_not_real(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            journal = Path(tmp) / 'journal.jsonl'
            t = 1700000010.0
            fake = _decision_body('a' * 64, 'fake', is_synthetic=True)
            fake['record']['consent']['research_data'] = False
            ingest(journal, 'u1', fake)
            ingest(journal, 'u1', _event_body('b' * 64, 'fake', 'notification_delivered', t))
            real = _decision_body('c' * 64, 'real')
            real['record']['surface'] = 'chat'
            ingest(journal, 'u1', real)
            shown = _event_body('d' * 64, 'real', 'shown', t)
            shown['record']['is_synthetic'] = 'true'
            ingest(journal, 'u1', shown)

            report = audit_id_binding_join_rate(journal, min_delivery_binding_rate=0.5)
            with self.subTest('excluded decision'):
                self.assertEqual(report['orphan_events'], 0)
            with self.subTest('invalid flag'):
                self.assertEqual(report['delivered_count'], 0)
                self.assertEqual(report['delivery_binding_rate'], 0.0)
                self.assertFalse(report['passed'])

    def test_withdrawal_excludes_the_person_across_cases(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            journal = Path(tmp) / 'journal.jsonl'
            for person, rid in (('u1', 'a'), ('u2', 'b')):
                decision = _decision_body(rid * 64, 'c1')
                decision['record']['surface'] = 'chat'
                ingest(journal, person, decision)
            ingest(journal, 'u1', _event_body('c' * 64, 'c1', 'shown', 1700000010.0))
            ingest(journal, 'u1', _decision_body('d' * 64, 'c2', treatment_assigned=False))
            ingest(journal, 'u1', _event_body('e' * 64, 'c2', 'consent_revoked', 1700000020.0))

            report = audit_id_binding_join_rate(journal)
            self.assertEqual(report['treated_decisions'], 1)
            self.assertEqual(report['no_send_control_decisions'], 0)
            self.assertEqual(report['delivered_count'], 0)
            self.assertEqual(report['orphan_events'], 0)
            self.assertEqual(report['revoked_excluded'], 3)

    def test_orphan_events_and_zero_delivery_binding_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            j = Path(tmp) / 'broken.jsonl'
            t0 = 1700000000.0
            ingest(j, 'u1', _decision_body('a' * 64, 'c1', treatment_assigned=True, is_synthetic=False, decision_point_at=t0))
            # Orphan outcome for mismatched user/case (simulates 835 sent -> 0 matched user IDs)
            ingest(j, 'u_mismatch', _event_body('b' * 64, 'c_missing', 'notification_delivered', t0 + 30))

            report = audit_id_binding_join_rate(j, min_delivery_binding_rate=0.5, max_orphan_event_rate=0.05)
            self.assertFalse(report['passed'])
            self.assertEqual(report['delivered_count'], 0)
            self.assertEqual(report['delivery_binding_rate'], 0.0)
            self.assertEqual(report['orphan_events'], 1)
            self.assertEqual(report['orphan_event_rate'], 1.0)


if __name__ == '__main__':
    unittest.main()
