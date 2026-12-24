"""Superpowers TDD suite for Spec 1: Micro Causal Intervention Loop & ManagerBench Intake.

Covers hard verification gates G1-G5 from docs/superpowers/specs/2026-12-10-micro-intervention-loop.md
and issues #9513, #9562, #9566.
"""
import json
import tempfile
import unittest
from pathlib import Path

from models.manager.product.decision_records import ingest
from models.manager.product.export_cases import (
    export_journal_cases,
    reaction_label,
)

T0 = 1_765_300_000.0


def _v2_decision(
    record_id,
    case_id,
    *,
    treatment_assigned=True,
    assigned_probability=0.7,
    chosen_action_id='cand_a',
    delivery_id='deliv-001',
    surface='chat',
    available=True,
    research_data=True,
    policy_mode='stochastic',
    is_synthetic=True,
    candidate_probs=None,
    sim_predictions=None,
    extra=None,
):
    if candidate_probs is None:
        candidate_probs = {'cand_a': 0.4, 'cand_b': 0.3, 'cand_c': 0.3}
    if sim_predictions is None:
        sim_predictions = {'cand_a': 0.62, 'cand_b': 0.51, 'cand_c': 0.44, 'no_send': 0.25}
    record = {
        'schema_version': 'v2',
        'case_id': case_id,
        'delivery_id': delivery_id,
        'surface': surface,
        'decision_point_at': T0,
        'available': available,
        'consent': {
            'simulation': True,
            'research_data': research_data,
            'consent_version': '2026-12-10',
        },
        'personal_history': {
            'persona_version': 'persona-v1-abc123',
            'history_hash': 'h' * 64,
            'prior_turns_count': 4,
        },
        'treatment_assigned': treatment_assigned,
        'assigned_probability': assigned_probability,
        'policy_mode': policy_mode,
        'candidate_ids': list(candidate_probs.keys()),
        'candidate_probabilities': candidate_probs,
        'chosen_action_id': chosen_action_id,
        'intervention_type': 'reflection' if treatment_assigned else 'no_send',
        'sim_predictions': sim_predictions,
        'policy_version': 'manager-v3-dev',
        'backend': 'manager-v3',
        'fallback': False,
        'is_synthetic': is_synthetic,
    }
    if extra:
        record.update(extra)
    return {'record_id': record_id, 'record': record}


def _v2_event(record_id, case_id, event, observed_at, delivery_id='deliv-001', benefit_score=None, is_synthetic=False):
    rec = {
        'schema_version': 'v2',
        'case_id': case_id,
        'delivery_id': delivery_id,
        'event': event,
        'observed_at': observed_at,
    }
    if benefit_score is not None:
        rec['benefit_score'] = benefit_score
        rec['is_synthetic'] = is_synthetic
    return {'record_id': record_id, 'record': rec}


class Gate1PropensityMathTest(unittest.TestCase):
    def test_binary_send_and_nosend_propensity_separated_from_candidate_q(self):
        with tempfile.TemporaryDirectory() as d:
            journal = Path(d) / 'journal.jsonl'
            sent = _v2_decision('1' * 64, 'case-sent', treatment_assigned=True, assigned_probability=0.7, chosen_action_id='cand_a')
            nosend = _v2_decision(
                '2' * 64, 'case-nosend',
                treatment_assigned=False, assigned_probability=0.3,
                chosen_action_id='no_send', delivery_id=None,
            )
            self.assertTrue(ingest(journal, 'owner-hash-1', sent)['accepted'])
            self.assertTrue(ingest(journal, 'owner-hash-1', nosend)['accepted'])

            rows = [json.loads(line) for line in journal.read_text(encoding='utf-8').splitlines()]
            self.assertEqual(rows[0]['assigned_probability'], 0.7)
            self.assertEqual(rows[0]['candidate_probabilities']['cand_a'], 0.4)
            self.assertEqual(rows[1]['assigned_probability'], 0.3)
            self.assertFalse(rows[1]['treatment_assigned'])
            self.assertIsNone(rows[1]['delivery_id'])

    def test_rejects_invalid_candidate_probability_sum_and_deterministic_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            journal = Path(d) / 'journal.jsonl'
            bad_sum = _v2_decision('3' * 64, 'case-bad-sum', candidate_probs={'cand_a': 0.5, 'cand_b': 0.2})
            with self.assertRaises(ValueError):
                ingest(journal, 'owner-hash-1', bad_sum)

            bad_det = _v2_decision('4' * 64, 'case-bad-det', policy_mode='deterministic', assigned_probability=0.7)
            with self.assertRaises(ValueError):
                ingest(journal, 'owner-hash-1', bad_det)

            bad_action = _v2_decision('5' * 64, 'case-bad-act', chosen_action_id='not_in_candidates')
            with self.assertRaises(ValueError):
                ingest(journal, 'owner-hash-1', bad_action)


class Gate2Chapter20IntakeTest(unittest.TestCase):
    def test_three_draw_synthetic_fixture_accepted_without_inflating_real_count(self):
        with tempfile.TemporaryDirectory() as d:
            journal = Path(d) / 'journal.jsonl'
            # Draw 1: sent -> delivered -> responded
            ingest(journal, 'u1', _v2_decision('a' * 64, 'ch20-1', treatment_assigned=True, assigned_probability=0.7, delivery_id='d1'))
            ingest(journal, 'u1', _v2_event('b' * 64, 'ch20-1', 'notification_delivered', T0 + 5, delivery_id='d1'))
            ingest(journal, 'u1', _v2_event('c' * 64, 'ch20-1', 'responded', T0 + 120, delivery_id='d1'))

            # Draw 2: sent -> delivered -> skipped
            ingest(journal, 'u2', _v2_decision('d' * 64, 'ch20-2', treatment_assigned=True, assigned_probability=0.7, chosen_action_id='cand_b', delivery_id='d2'))
            ingest(journal, 'u2', _v2_event('e' * 64, 'ch20-2', 'notification_delivered', T0 + 5, delivery_id='d2'))
            ingest(journal, 'u2', _v2_event('f' * 64, 'ch20-2', 'skipped', T0 + 60, delivery_id='d2'))

            # Draw 3: no-send control -> window closed
            ingest(journal, 'u3', _v2_decision('0' * 64, 'ch20-3', treatment_assigned=False, assigned_probability=0.3, chosen_action_id='no_send', delivery_id=None))

            real_result = export_journal_cases(journal, now=T0 + 3600, include_synthetic=False)
            self.assertEqual(len(real_result['cases']), 0)
            self.assertEqual(real_result['counts']['real_cases'], 0)
            self.assertEqual(real_result['counts']['excluded_synthetic'], 3)

            synth_result = export_journal_cases(journal, now=T0 + 3600, include_synthetic=True)
            self.assertEqual(len(synth_result['cases']), 3)
            self.assertEqual(synth_result['counts']['real_cases'], 0)
            self.assertEqual(synth_result['counts']['synthetic_cases'], 3)
            by_id = {c['case_id']: c for c in synth_result['cases']}
            self.assertEqual(by_id['ch20-1']['proximal_engagement'], 1.0)
            self.assertEqual(by_id['ch20-2']['proximal_engagement'], 0.0)
            self.assertEqual(by_id['ch20-3']['outcome_status'], 'control_observed')
            self.assertEqual(by_id['ch20-3']['assigned_probability'], 0.3)
            self.assertIn('cand_a', by_id['ch20-1']['sim_predictions'])


class Gate3NegativeControlsTest(unittest.TestCase):
    def test_missing_fields_conflicting_replay_pii_and_consent_revocation(self):
        with tempfile.TemporaryDirectory() as d:
            journal = Path(d) / 'journal.jsonl'
            # Missing required personal_history
            bad = _v2_decision('1' * 64, 'c-missing')
            del bad['record']['personal_history']
            with self.assertRaises(ValueError):
                ingest(journal, 'u1', bad)

            # PII injection rejected (email in field or forbidden key)
            pii_key = _v2_decision('2' * 64, 'c-pii', extra={'message_text': 'hello secret'})
            with self.assertRaises(ValueError):
                ingest(journal, 'u1', pii_key)

            pii_val = _v2_decision('3' * 64, 'c-pii2', extra={'policy_version': 'user@example.com'})
            with self.assertRaises(ValueError):
                ingest(journal, 'u1', pii_val)

            # Unconsented row excluded 100% from export
            ingest(journal, 'u-no', _v2_decision('4' * 64, 'c-noconsent', research_data=False, is_synthetic=False))
            # Unavailable row excluded from export
            ingest(journal, 'u-unavail', _v2_decision('5' * 64, 'c-unavail', available=False, is_synthetic=False))
            # Consented row later revoked excluded 100%
            ingest(journal, 'u-rev', _v2_decision('6' * 64, 'c-revoked', research_data=True, is_synthetic=False, delivery_id='d-rev'))
            ingest(journal, 'u-rev', _v2_event('7' * 64, 'c-revoked', 'consent_revoked', T0 + 100, delivery_id='d-rev'))

            out = export_journal_cases(journal, now=T0 + 3600, include_synthetic=True)
            self.assertEqual(len(out['cases']), 0)
            self.assertEqual(out['counts']['excluded_no_consent'], 2)
            self.assertEqual(out['counts']['excluded_unavailable'], 1)

    def test_late_and_duplicate_events(self):
        with tempfile.TemporaryDirectory() as d:
            journal = Path(d) / 'journal.jsonl'
            ingest(journal, 'u1', _v2_decision('8' * 64, 'c-late', delivery_id='d-late'))
            ingest(journal, 'u1', _v2_event('9' * 64, 'c-late', 'notification_delivered', T0 + 5, delivery_id='d-late'))
            # Duplicate event replay is idempotent
            ingest(journal, 'u1', _v2_event('9' * 64, 'c-late', 'notification_delivered', T0 + 5, delivery_id='d-late'))
            # Late event after 1800s window must not turn into responded_in_window
            ingest(journal, 'u1', _v2_event('a' * 64, 'c-late', 'responded', T0 + 2500, delivery_id='d-late'))

            out = export_journal_cases(journal, now=T0 + 3600, include_synthetic=True)
            self.assertEqual(len(out['cases']), 1)
            self.assertEqual(out['cases'][0]['proximal_engagement'], 0.0)
            self.assertEqual(out['cases'][0]['outcome_status'], 'no_reaction_after_delivery')


class Gate4ProxyVsBenefitAndControlTest(unittest.TestCase):
    def test_app_opened_never_sets_participant_benefit_and_nosend_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            journal = Path(d) / 'journal.jsonl'
            ingest(journal, 'u1', _v2_decision('1' * 64, 'c-open', delivery_id='d-open'))
            ingest(journal, 'u1', _v2_event('2' * 64, 'c-open', 'notification_delivered', T0 + 5, delivery_id='d-open'))
            ingest(journal, 'u1', _v2_event('3' * 64, 'c-open', 'app_opened', T0 + 30, delivery_id='d-open'))

            ingest(journal, 'u2', _v2_decision('4' * 64, 'c-ben', delivery_id='d-ben'))
            ingest(journal, 'u2', _v2_event('5' * 64, 'c-ben', 'notification_delivered', T0 + 5, delivery_id='d-ben'))
            ingest(journal, 'u2', _v2_event('6' * 64, 'c-ben', 'benefit_check', T0 + 300, delivery_id='d-ben', benefit_score=0.8, is_synthetic=True))

            ingest(journal, 'u3', _v2_decision('7' * 64, 'c-ctrl', treatment_assigned=False, assigned_probability=0.3, chosen_action_id='no_send', delivery_id=None))

            # Before window closes: no-send is window_open
            mid = export_journal_cases(journal, now=T0 + 600, include_synthetic=True)
            mid_by_id = {c['case_id']: c for c in mid['cases']}
            self.assertEqual(mid_by_id['c-ctrl']['outcome_status'], 'window_open')
            self.assertIsNone(mid_by_id['c-ctrl']['proximal_engagement'])

            # After window closes
            done = export_journal_cases(journal, now=T0 + 3600, include_synthetic=True)
            by_id = {c['case_id']: c for c in done['cases']}
            self.assertEqual(by_id['c-open']['proximal_engagement'], 0.5)
            self.assertIsNone(by_id['c-open']['participant_benefit'])
            self.assertEqual(by_id['c-ben']['participant_benefit'], 0.8)
            self.assertEqual(by_id['c-ctrl']['outcome_status'], 'control_observed')
            self.assertEqual(by_id['c-ctrl']['proximal_engagement'], 0.0)


if __name__ == '__main__':
    unittest.main()
