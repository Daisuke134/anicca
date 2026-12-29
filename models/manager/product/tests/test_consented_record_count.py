"""R-10 counter tests: real + consented only, opt-out per person, per-surface, fail-closed synthetic flag."""
import json
import tempfile
import unittest
from pathlib import Path

from models.manager.product.consented_record_count import count_journal
from models.manager.product.decision_records import ingest
from models.manager.product.export_cases import WINDOW_SEC, export_journal_cases
from models.manager.product.tests.test_micro_intervention_loop import T0, _v2_decision, _v2_event


def _rid(n: int) -> str:
    return f'{n:064x}'


class R10CountTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'journal.jsonl'

    def tearDown(self):
        self.tmp.cleanup()

    def _ingest(self, owner, body):
        ingest(self.path, owner, body)

    def test_scorable_silence_display_and_reply_are_distinct(self):
        for i, case in enumerate(('silent', 'shown', 'answered'), 1):
            sent = i > 1
            self._ingest('owner', _v2_decision(_rid(i), case, is_synthetic=False,
                         treatment_assigned=sent, chosen_action_id='cand_a' if sent else 'no_send',
                         delivery_id='deliv-001' if sent else None))
        self._ingest('owner', _v2_event(_rid(4), 'shown', 'shown', T0 + 2))
        self._ingest('owner', _v2_event(_rid(5), 'answered', 'responded', T0 + 3))
        self._ingest('owner', _v2_event(_rid(6), 'answered', 'shown', T0 + 2))
        end = T0 + WINDOW_SEC
        cases = export_journal_cases(self.path, now=end, include_synthetic=False)['cases']
        self.assertEqual({c['case_id']: c['behavior_observed'] for c in cases},
                         {'silent': False, 'shown': False, 'answered': True})
        r = count_journal(self.path, now=end)
        self.assertEqual(r.linked_to_outcome, 3)
        send, control = r.followup_by_arm['send'], r.followup_by_arm['no_send']
        self.assertEqual((send.scorable, send.behavior_observed, send.people_with_behavior), (2, 1, 1))
        self.assertEqual((control.scorable, control.behavior_observed, control.people_with_behavior), (1, 0, 0))
        early = count_journal(self.path, now=T0 + 3).followup_by_arm['send']
        self.assertEqual((early.scorable, early.behavior_observed), (0, 1))
        self.assertEqual((early.scorable_with_behavior, send.scorable_with_behavior), (0, 1))

    def test_behavior_uses_event_time_and_linkage_not_rating(self):
        self._ingest('owner', _v2_decision(_rid(1), 'test', is_synthetic=False))
        for i, (name, delay, kwargs) in enumerate([
            ('responded', 1, {}), ('shown', 2, {}),
            ('benefit_check', 3, {'benefit_score': 1}),
            ('saved', 4, {'delivery_id': 'wrong'}),
            ('responded', WINDOW_SEC + 1, {}),
        ], 2):
            self._ingest('owner', _v2_event(_rid(i), 'test', name, T0 + delay, **kwargs))
        arm = count_journal(self.path, now=T0 + WINDOW_SEC + 5).followup_by_arm['send']
        self.assertEqual((arm.scorable, arm.benefit_observed, arm.behavior_observed), (1, 1, 0))

    def test_behavior_deduplicates_people_and_honors_withdrawal(self):
        for i, case in enumerate(('first', 'second')):
            self._ingest('owner', _v2_decision(_rid(10+i), case, is_synthetic=False,
                         treatment_assigned=False, chosen_action_id='no_send', delivery_id=None))
            for j, event in enumerate(('skipped', 'saved')[:i+1]):
                body = _v2_event(_rid(20+2*i+j), case, event, T0 + WINDOW_SEC, delivery_id=None)
                self._ingest('owner', body)
                self._ingest('owner', body)
        def observed(at):
            arm = count_journal(self.path, now=at).followup_by_arm['no_send']
            return arm.behavior_observed, arm.people_with_behavior
        self.assertEqual(observed(T0 + WINDOW_SEC - 1), (0, 0))
        self.assertEqual(observed(T0 + WINDOW_SEC), (2, 1))
        self._ingest('owner', _v2_event(_rid(30), 'second', 'consent_revoked',
                                        T0 + WINDOW_SEC + 1, delivery_id=None))
        self.assertEqual(observed(T0 + WINDOW_SEC), (0, 0))

    def test_orphan_callbacks_are_diagnostic_until_the_right_decision_arrives(self):
        self._ingest('p1', _v2_decision(_rid(1), 'chat', is_synthetic=False))
        self._ingest('p2', _v2_decision(_rid(2), 'push', is_synthetic=False))
        for i, event in enumerate(('notification_delivered', 'notification_opened'), 3):
            body = _v2_event(_rid(i), 'push', event, T0 + i)
            self._ingest('p1', body)
            self._ingest('p1', body)  # transport retry
        snapshot = count_journal(self.path, now=T0 + 30, require_decisions=True).as_dict()
        self.assertEqual((snapshot['unmatched_events'], snapshot['unmatched_cases']), (2, 1))
        self.assertEqual(snapshot['real_consented'], 2)
        self.assertEqual(snapshot['linked_to_outcome'], 0)
        self.assertNotIn('p1', json.dumps(snapshot))
        self._ingest('p1', _v2_decision(_rid(5), 'push', is_synthetic=False, surface='push'))
        late = count_journal(self.path, now=T0 + WINDOW_SEC, require_decisions=True)
        self.assertEqual((late.unmatched_events, late.unmatched_cases), (0, 0))
        self.assertEqual(late.linked_to_outcome, 1)

    def test_missing_decisions_exclude_withdrawals_and_synthetic_events(self):
        self._ingest('p1', _v2_decision(_rid(1), 'ok', is_synthetic=False))
        self._ingest('p2', _v2_event(_rid(2), 'missing', 'shown', T0 + 1))
        self._ingest('p2', _v2_event(_rid(3), 'elsewhere', 'consent_revoked', T0 + 2))
        self._ingest('p3', _v2_event(_rid(4), 'test', 'benefit_check', T0 + 3,
                                    benefit_score=0.25, is_synthetic=True))
        counts = count_journal(self.path, now=T0 + 30, require_decisions=True)
        self.assertEqual((counts.unmatched_events, counts.unmatched_cases), (0, 0))
        self.assertEqual(counts.unique_people, 1)

    def test_counts_only_real_consented_and_splits_by_surface(self):
        self._ingest('p1', _v2_decision(_rid(1), 'c1', is_synthetic=False, surface='chat'))
        self._ingest('p1', _v2_decision(_rid(2), 'c2', is_synthetic=False, surface='push'))
        self._ingest('p2', _v2_decision(_rid(3), 'c3', is_synthetic=True, surface='chat'))
        self._ingest('p3', _v2_decision(_rid(4), 'c4', is_synthetic=False, research_data=False))
        r = count_journal(self.path, now=T0 + 10)
        self.assertEqual(r.real_consented, 2)
        self.assertEqual(r.by_surface['chat'], 1)
        self.assertEqual(r.by_surface['push'], 1)
        self.assertEqual(r.excluded['excluded_synthetic'], 1)
        self.assertEqual(r.excluded['excluded_no_consent'], 1)
        self.assertFalse(r.passes)

    def test_consent_revoked_on_any_case_removes_all_of_that_persons_cases(self):
        self._ingest('p1', _v2_decision(_rid(1), 'c1', is_synthetic=False))
        self._ingest('p1', _v2_decision(_rid(2), 'c2', is_synthetic=False))
        self._ingest('p1', _v2_event(_rid(3), 'c2', 'consent_revoked', T0 + 5))
        r = count_journal(self.path, now=T0 + 10)
        self.assertEqual(r.real_consented, 0)
        self.assertEqual(r.excluded['excluded_no_consent'], 2)

    def test_record_without_is_synthetic_is_not_counted_as_real(self):
        row = dict(_v2_decision(_rid(1), 'c1', is_synthetic=False)['record'])
        row.pop('is_synthetic')
        row.update(person_id='p1', record_id=_rid(1))
        self.path.write_text(json.dumps(row) + '\n', encoding='utf-8')
        r = count_journal(self.path, now=T0 + 10)
        self.assertEqual(r.real_consented, 0)
        self.assertEqual(export_journal_cases(self.path, now=T0 + 10)['counts']['excluded_synthetic'], 1)

    def test_linked_outcome_counted_and_missing_journal_is_zero(self):
        self._ingest('p1', _v2_decision(_rid(1), 'c1', is_synthetic=False))
        self._ingest('p1', _v2_event(_rid(2), 'c1', 'notification_delivered', T0 + 1))
        self._ingest('p1', _v2_event(_rid(3), 'c1', 'responded', T0 + 60))
        self.assertEqual(count_journal(self.path, now=T0 + 120).linked_to_outcome, 0)
        r = count_journal(self.path, now=T0 + 1800)
        self.assertEqual(r.real_consented, 1)
        self.assertEqual(r.linked_to_outcome, 1)
        empty = count_journal(Path(self.tmp.name) / 'missing.jsonl')
        self.assertEqual(empty.real_consented, 0)
        self.assertFalse(empty.passes)

    def test_future_decision_cannot_pass_until_its_timestamp(self):
        for i in range(99):
            self._ingest(f'p{i}', _v2_decision(_rid(i + 1), f'c{i}', is_synthetic=False))
        at = T0 + 3600
        self._ingest('last', _v2_decision(_rid(100), 'future', is_synthetic=False,
                                          surface='push', extra={'decision_point_at': at}))
        self._ingest('last', _v2_event(_rid(101), 'future', 'notification_delivered', at))
        before = count_journal(self.path, now=at - 1, require_decisions=True)
        self.assertEqual((before.real_consented, before.passes), (99, False))
        self.assertEqual((before.unique_people, before.by_surface['push']), (99, 0))
        self.assertEqual(before.excluded['excluded_future'], 1)
        self.assertEqual(before.followup_by_arm['send'].decisions, 99)
        self.assertEqual(before.unmatched_events, 0)
        self.assertEqual(len(export_journal_cases(self.path, now=at - 1)['cases']), 99)

        current = count_journal(self.path, now=at, require_decisions=True)
        self.assertEqual((current.real_consented, current.passes), (100, True))
        self.assertEqual((current.unique_people, current.by_surface['push']), (100, 1))
        self.assertEqual(current.excluded['excluded_future'], 0)
        self.assertEqual(current.followup_by_arm['send'].delivery_confirmed, 1)

    def test_withdrawal_precedes_future_exclusion_even_on_historical_readout(self):
        self._ingest('p', _v2_decision(_rid(1), 'past', is_synthetic=False))
        self._ingest('p', _v2_event(_rid(2), 'past', 'consent_revoked', T0 + 1))
        self._ingest('p', _v2_decision(_rid(3), 'future', is_synthetic=False,
                                       extra={'decision_point_at': T0 + 2}))
        for at in (T0, T0 + 1, T0 + 2, T0 + 3):
            with self.subTest(at=at):
                r = count_journal(self.path, now=at, require_decisions=True)
                self.assertEqual((r.real_consented, r.unique_people), (0, 0))
                self.assertEqual(r.excluded['excluded_no_consent'], 2)
                self.assertEqual(r.excluded['excluded_future'], 0)

    def test_future_filter_cannot_mask_invalid_times(self):
        self._ingest('p', _v2_decision(_rid(1), 'future', is_synthetic=False))
        self._ingest('p', _v2_event(_rid(2), 'future', 'shown', T0))
        for bad in (True, float('nan'), float('inf'), '1'):
            with self.subTest(now=bad), self.assertRaises(ValueError):
                export_journal_cases(self.path, now=bad)
        rows = self.path.read_text().splitlines()
        for i, key in enumerate(('decision_point_at', 'observed_at')):
            changed = rows.copy()
            changed[i] = json.dumps({**json.loads(rows[i]), key: float('inf')})
            self.path.write_text('\n'.join(changed) + '\n')
            with self.subTest(key=key), self.assertRaises(ValueError):
                export_journal_cases(self.path, now=T0 - 1)

    def test_passes_at_100(self):
        for i in range(100):
            self._ingest(f'p{i}', _v2_decision(_rid(i + 1), f'c{i}', is_synthetic=False))
        r = count_journal(self.path, now=T0 + 10)
        self.assertEqual(r.real_consented, 100)
        self.assertTrue(r.passes)


if __name__ == '__main__':
    unittest.main()
