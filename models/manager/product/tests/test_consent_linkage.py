"""R-10 read-only linkage diagnostics. All journals here are local test fixtures."""
import json
import tempfile
import unittest
from pathlib import Path

from models.manager.product.consented_record_count import count_journal
from models.manager.product.decision_records import ingest, summarize
from models.manager.product.export_cases import WINDOW_SEC, export_journal_cases
from models.manager.product.tests.test_micro_intervention_loop import T0, _v2_decision, _v2_event


class ConsentLinkageTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'journal.jsonl'
        self.sequence = 0

    def append(self, owner, factory, case, *args, **kwargs):
        self.sequence += 1
        ingest(self.path, owner, factory(f'{self.sequence:064x}', case, *args, **kwargs))

    def test_control_is_not_failed_delivery_and_missing_is_not_zero(self):
        self.append('owner-secret', _v2_decision, 'sent', is_synthetic=False)
        self.append('owner-secret', _v2_decision, 'control', is_synthetic=False,
                    treatment_assigned=False, delivery_id=None, chosen_action_id='no_send')
        self.append('owner-secret', _v2_event, 'control', 'benefit_check', T0 + 300,
                    delivery_id=None, benefit_score=0.0)
        self.append('second', _v2_decision, 'sent', is_synthetic=False)
        self.append('second', _v2_event, 'sent', 'shown', T0 + 6)
        self.append('second', _v2_event, 'sent', 'app_opened', T0 + 9)
        before = self.path.read_bytes()
        early = count_journal(self.path, now=T0 + 60)
        self.assertEqual(early.followup_by_arm['no_send'].benefit_pending, 1)
        self.assertEqual(early.followup_by_arm['send'].benefit_pending, 2)
        late = count_journal(self.path, now=T0 + WINDOW_SEC)
        self.assertEqual(late.real_consented, 3)
        self.assertEqual(late.unique_people, 2)
        self.assertEqual(late.linked_to_outcome, 1)  # The control rating alone is not an action.
        self.assertEqual(late.followup_by_arm['send'].delivery_unconfirmed, 1)
        self.assertEqual(late.followup_by_arm['send'].benefit_missing, 2)
        self.assertEqual(late.followup_by_arm['no_send'].delivery_unconfirmed, 0)
        self.assertEqual(late.followup_by_arm['no_send'].benefit_observed, 1)
        self.assertNotIn('owner-secret', json.dumps(late.as_dict()))
        self.assertEqual(before, self.path.read_bytes())

    def test_conflicting_delivery_cannot_link_engagement_or_benefit(self):
        self.append('person', _v2_decision, 'case', is_synthetic=False)
        self.append('person', _v2_event, 'case', 'shown', T0 + 1, delivery_id='other')
        self.append('person', _v2_event, 'case', 'responded', T0 + 2, delivery_id='other')
        self.append('person', _v2_event, 'case', 'benefit_check', T0 + 3,
                    delivery_id='other', benefit_score=1.0)
        result = count_journal(self.path, now=T0 + WINDOW_SEC)
        self.assertEqual(result.linked_to_outcome, 0)
        self.assertEqual(result.mismatched_delivery_events, 3)
        self.assertEqual(result.followup_by_arm['send'].benefit_missing, 1)

    def test_late_delivery_and_unconfirmed_open_cannot_link_an_outcome(self):
        self.append('person', _v2_decision, 'case', is_synthetic=False)
        self.append('person', _v2_event, 'case', 'shown', T0 - 1)
        self.append('person', _v2_event, 'case', 'shown', T0 + WINDOW_SEC + 1)
        self.append('person', _v2_event, 'case', 'app_opened', T0 + 5)
        result = export_journal_cases(self.path, now=T0 + WINDOW_SEC + 2)['cases'][0]
        self.assertIsNone(result['proximal_engagement'])
        self.assertEqual(result['outcome_status'], 'delivery_unconfirmed')

    def test_case_only_followup_and_delivery_use_the_as_of_cutoff(self):
        self.append('person', _v2_decision, 'case', is_synthetic=False)
        self.append('person', _v2_event, 'case', 'shown', T0 + 5)
        self.append('person', _v2_event, 'case', 'benefit_check', T0 + 8,
                    delivery_id=None, benefit_score=0.4)
        self.append('person', _v2_event, 'case', 'benefit_check', T0 + 9,
                    delivery_id=None, benefit_score=0.5)
        early = count_journal(self.path, now=T0 + 4)
        self.assertEqual(early.followup_by_arm['send'].delivery_unconfirmed, 1)
        self.assertEqual(early.followup_by_arm['send'].benefit_pending, 1)
        late = count_journal(self.path, now=T0 + WINDOW_SEC)
        self.assertEqual(late.followup_by_arm['send'].delivery_unconfirmed, 0)
        self.assertEqual(late.followup_by_arm['send'].benefit_observed, 1)
        self.assertEqual(late.mismatched_delivery_events, 0)

    def test_early_actions_do_not_attach_to_a_later_delivery(self):
        for event in ('responded', 'app_opened', 'skipped'):
            self.append('person', _v2_decision, event, is_synthetic=False)
            self.append('person', _v2_event, event, 'shown', T0 + 1, delivery_id='different')
            self.append('person', _v2_event, event, event, T0 + 3)
            self.append('person', _v2_event, event, 'benefit_check', T0 + 4,
                        delivery_id=None, benefit_score=0.7)
            self.append('person', _v2_event, event, 'shown', T0 + 45)
        rows = export_journal_cases(self.path, now=T0 + WINDOW_SEC)['cases']
        self.assertEqual(len(rows), 3)
        for row in rows:
            with self.subTest(case=row['case_id']):
                self.assertEqual(row['outcome_status'], 'no_reaction_after_delivery')
                self.assertEqual(row['proximal_engagement'], 0.0)
                self.assertEqual(row['participant_benefit'], 0.7)
                self.assertTrue(row['delivery_confirmed'])
                self.assertIsNone(row['post_exposure_benefit'])

    def test_first_delivery_time_even_when_callbacks_arrive_out_of_order(self):
        for event in ('responded', 'app_opened', 'skipped'):
            self.append('person', _v2_decision, event, is_synthetic=False)
            self.append('person', _v2_event, event, 'shown', T0 + 45)
            self.append('person', _v2_event, event, event, T0 + 3)
            self.append('person', _v2_event, event, 'notification_delivered', T0 + 3)
        mid = export_journal_cases(self.path, now=T0 + WINDOW_SEC - 1)['cases']
        for row in mid:
            self.assertEqual(row['outcome_status'], 'window_open')
            self.assertIsNone(row['proximal_engagement'])
        closed = export_journal_cases(self.path, now=T0 + WINDOW_SEC)['cases']
        self.assertEqual({row['case_id']: row['outcome_status'] for row in closed}, {
            'app_opened': 'engaged_in_window', 'responded': 'responded_in_window',
            'skipped': 'skipped_after_delivery',
        })

    def test_revoke_even_with_conflicting_delivery_and_exclude_synthetic(self):
        self.append('person', _v2_decision, 'case', is_synthetic=False)
        self.append('person', _v2_event, 'case', 'shown', T0 + 1, delivery_id='conflict')
        self.append('person', _v2_event, 'case', 'consent_revoked', T0 + 2, delivery_id='other')
        self.append('synthetic', _v2_decision, 'case', is_synthetic=True)
        self.append('optout', _v2_decision, 'case', is_synthetic=False, research_data=False)
        result = count_journal(self.path, now=T0 + WINDOW_SEC)
        self.assertEqual(result.unique_people, 0)
        self.assertEqual(result.mismatched_delivery_events, 0)
        self.assertEqual(result.followup_by_arm['send'].decisions, 0)

    def test_assignment_followup_and_confirmed_exposure_have_distinct_denominators(self):
        for case in ('early', 'unconfirmed', 'positive', 'zero'):
            self.append('p', _v2_decision, case, is_synthetic=False)
            self.append('p', _v2_event, case, 'benefit_check', T0 + 2, benefit_score=0.9)
        self.append('p', _v2_event, 'early', 'shown', T0 + 4)
        self.append('p', _v2_event, 'unconfirmed', 'shown', T0 + 1, delivery_id='other')
        self.append('p', _v2_event, 'positive', 'shown', T0 + 1)
        self.append('p', _v2_event, 'zero', 'notification_delivered', T0 + 4)
        self.append('p', _v2_event, 'zero', 'benefit_check', T0 + WINDOW_SEC, benefit_score=0.0)
        self.append('p', _v2_event, 'zero', 'benefit_check', T0 + WINDOW_SEC + 1, benefit_score=1.0)
        self.append('p', _v2_decision, 'control', is_synthetic=False, treatment_assigned=False,
                    chosen_action_id='no_send', delivery_id=None)
        self.append('p', _v2_event, 'control', 'benefit_check', T0, delivery_id=None, benefit_score=0.4)

        before = self.path.read_bytes()
        now = T0 + WINDOW_SEC + 1
        rows = export_journal_cases(self.path, now=now)['cases']
        self.assertEqual({r['case_id']: (r['participant_benefit'], r['delivery_confirmed'],
                                        r['post_exposure_benefit']) for r in rows}, {
            'early': (0.9, True, None), 'unconfirmed': (0.9, False, None),
            'positive': (0.9, True, 0.9), 'zero': (0.0, True, 0.0),
            'control': (0.4, False, None),
        })
        arms = count_journal(self.path, now=now).followup_by_arm
        self.assertEqual(arms['send'].benefit_observed, 4)
        self.assertEqual(arms['send'].delivery_confirmed, 3)
        self.assertEqual(arms['send'].post_exposure_benefit_observed, 2)
        self.assertEqual(arms['no_send'].benefit_observed, 1)
        self.assertEqual(arms['no_send'].delivery_confirmed, 0)
        self.assertEqual(arms['no_send'].post_exposure_benefit_observed, 0)

        result = summarize(self.path)
        self.assertEqual(result['real_outcomes_measured'], 4)
        self.assertEqual(result['real_suffering_reduced_count'], 3)
        self.assertEqual(result['delivery_confirmed'], 3)
        self.assertEqual(result['post_exposure_benefit_observed'], 2)
        self.assertEqual(result['post_exposure_benefit_at_least_0_6'], 1)
        self.assertEqual(before, self.path.read_bytes())
        self.append('p', _v2_event, 'early', 'consent_revoked', T0 + 100)
        self.assertEqual(summarize(self.path)['post_exposure_benefit_observed'], 0)

    def test_first_delivery_and_latest_score_use_event_time_as_of_readout(self):
        self.append('p', _v2_decision, 'a', is_synthetic=False)
        self.append('p', _v2_event, 'a', 'shown', T0 + 45)
        self.append('p', _v2_event, 'a', 'benefit_check', T0 + 4, benefit_score=0.8)
        self.append('p', _v2_event, 'a', 'benefit_check', T0 + 3, benefit_score=0.2)
        self.append('p', _v2_event, 'a', 'notification_delivered', T0 + 3)
        for seconds, expected in ((2, None), (3, 0.2), (4, 0.8), (WINDOW_SEC, 0.8)):
            with self.subTest(seconds=seconds):
                row = export_journal_cases(self.path, now=T0 + seconds)['cases'][0]
                self.assertEqual(row['post_exposure_benefit'], expected)
                self.assertEqual(row['delivery_confirmed'], seconds >= 3)

    def test_missing_and_invalid_event_timestamps_cannot_establish_exposure(self):
        self.append('p', _v2_decision, 'a', is_synthetic=False)
        self.append('p', _v2_event, 'a', 'shown', T0 + 1)
        self.append('p', _v2_event, 'a', 'benefit_check', T0 + 2, benefit_score=1.0)
        lines = self.path.read_text().splitlines()
        for index in (1, 2):
            for stamp in (None, True, float('nan'), float('inf'), '1'):
                with self.subTest(index=index, stamp=stamp):
                    record = json.loads(lines[index])
                    if stamp is None:
                        del record['observed_at']
                    else:
                        record['observed_at'] = stamp
                    rows = lines.copy()
                    rows[index] = json.dumps(record)
                    self.path.write_text('\n'.join(rows) + '\n')
                    with self.assertRaises(ValueError):
                        export_journal_cases(self.path, now=T0 + WINDOW_SEC)
