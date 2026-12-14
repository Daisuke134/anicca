"""R-10 counter tests: real + consented only, opt-out per person, per-surface, fail-closed synthetic flag."""
import json
import tempfile
import unittest
from pathlib import Path

from models.manager.product.consented_record_count import count_journal
from models.manager.product.decision_records import ingest
from models.manager.product.export_cases import export_journal_cases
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

    def test_passes_at_100(self):
        for i in range(100):
            self._ingest(f'p{i}', _v2_decision(_rid(i + 1), f'c{i}', is_synthetic=False))
        r = count_journal(self.path, now=T0 + 10)
        self.assertEqual(r.real_consented, 100)
        self.assertTrue(r.passes)


if __name__ == '__main__':
    unittest.main()
