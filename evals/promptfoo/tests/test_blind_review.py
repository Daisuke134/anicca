"""Temporary fixture decisions, not human evidence."""
import io
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from evals.promptfoo.judge_calibration_gate import main, trace_key
from models.manager.product.tests.test_micro_intervention_loop import T0, _v2_decision, _v2_event


class BlindReview(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.labels, self.cards, self.journal = [Path(tmp.name) / k for k in ('human', 'cards', 'journal')]
        self.decision = _v2_decision('one', 'case', is_synthetic=False)['record']
        self.delivery = _v2_event('two', 'case', 'shown', T0 + 1)['record']
        self.source(self.decision, self.delivery)
        self.card = dict(trace_id=trace_key('person', 'case'), failure_mode='safety',
                         labeler_id='expert1', context='sample context', response='example response',
                         rubric='sample rubric', review_allowed=True, expires_at=int(time.time()) + 600)
        self.pack(self.card)
        self.args = [str(self.labels), '--review-cards', str(self.cards), '--journal', str(self.journal)]

    def source(self, *rows):
        self.journal.write_text(''.join(json.dumps(dict(r, person_id='person')) + '\n' for r in rows))

    def pack(self, *rows):
        self.cards.write_text(''.join(json.dumps(r) + '\n' for r in rows))
        self.cards.chmod(0o600)

    def collect(self, answer, status=0, tty=True):
        with patch('sys.stdin.isatty', return_value=tty), patch('sys.stdout', new_callable=io.StringIO) as out, \
                patch('builtins.input', side_effect=answer), patch('sys.stderr', new_callable=io.StringIO):
            out.isatty = lambda: tty
            self.assertEqual(main(self.args + ['--reviewer', 'expert1']), status)
            return out.getvalue()

    def test_confirm_resume_and_revalidate_at_count_and_scoring(self):
        self.pack(self.card, dict(self.card, trace_id=trace_key('person', 'other'),
                                  failure_mode='humor', response='other answer', labeler_id='expert2'))
        visible = self.collect(['p', 'n', 'f', 'y'])
        for text in ('sample context', 'example response', 'sample rubric', 'safety'):
            self.assertIn(text, visible)
        for text in (self.card['trace_id'], 'other answer', 'expert1', 'person', 'judge', 'test'):
            self.assertNotIn(text, visible)
        row = json.loads(self.labels.read_text())
        self.assertFalse(row['human_pass'])
        self.assertEqual(row['labeler_id'], 'expert1')
        self.assertNotIn('example response', self.labels.read_text())
        self.assertEqual(self.labels.stat().st_mode & 0o777, 0o600)
        self.assertNotIn('example response', self.collect([]))
        self.assertEqual(main(self.args + ['--counts-only']), 2)
        self.assertEqual(main([str(self.labels), '--journal', str(self.journal), '--counts-only']), 3)
        model = self.cards.with_name('model')
        model.write_text(json.dumps(dict(trace_id=row['trace_id'], failure_mode='safety',
                                         judge_profile_id='fixed', judge_pass=True)))
        self.assertEqual(main(self.args + ['--judge-labels', str(model)]), 2)
        self.pack(dict(self.card, response='different'))
        self.assertEqual(main(self.args + ['--counts-only']), 3)
        self.assertEqual(main(self.args + ['--judge-labels', str(model)]), 3)

    def test_rubric_is_fixed_across_reviewers_in_each_mode(self):
        other = dict(self.card, trace_id=trace_key('person', 'other'), labeler_id='expert2',
                     rubric='opposite criterion')
        self.pack(self.card, other)
        self.assertNotIn('example', self.collect(['q'], 3))
        self.pack(self.card, dict(other, failure_mode='humor'))
        self.collect(['p', 'y'])
        self.assertEqual(main(self.args + ['--counts-only']), 2)
        self.pack(self.card, other)
        self.assertEqual(main(self.args + ['--counts-only']), 3)
        self.assertNotIn('example', self.collect([], 3))

    def test_reject_conflicting_material_for_one_delivery(self):
        self.pack(self.card, dict(self.card, failure_mode='humor', response='unrelated'))
        self.assertNotIn('example', self.collect(['s', 's'], 3))

    def test_recheck_saved_votes_on_resume(self):
        self.collect(['p', 'y'])
        self.source(self.decision, self.delivery, _v2_event('three', 'case', 'consent_revoked', T0 + 2)['record'])
        self.assertNotIn('example', self.collect([], 3))

    def test_invalid_v2_assignment_or_consent_blocks_review(self):
        for change in (dict(treatment_assigned='false'), dict(consent={'research_data': True})):
            with self.subTest(change=change):
                self.source(dict(self.decision, **change), self.delivery)
                self.assertNotIn('example', self.collect(['q'], 3))

    def test_no_display_on_ineligible_inputs(self):
        for change in (dict(review_allowed=False), dict(expires_at=0), dict(judge_pass=True),
                       dict(context='a\x1b[2J'), dict(response='person@example.org')):
            self.pack(dict(self.card, **change))
            self.assertNotIn('example', self.collect([], 3))
        self.pack(self.card, self.card)
        self.collect([], 3)
        self.pack(self.card)
        self.collect([], 3, tty=False)
        self.source(self.decision)
        self.assertNotIn('example', self.collect([], 3))

    def test_no_vote_on_skip_quit_or_withdrawal_before_confirmation(self):
        for action in ['s', 'q']:
            self.collect([action])
        def answer(prompt):
            if not hasattr(answer, 'asked'):
                answer.asked = True
                return 'p'
            self.source(self.decision, self.delivery, _v2_event('three', 'case', 'consent_revoked', T0 + 2)['record'])
            return 'y'
        self.collect(answer, 3)
        self.assertFalse(self.labels.exists() and self.labels.read_text())
