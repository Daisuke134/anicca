"""Tests for the R-11 judge calibration gate (human labels -> held-out TPR/TNR)."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from models.manager.product.tests.test_micro_intervention_loop import T0, _v2_decision, _v2_event
from evals.promptfoo.judge_calibration_gate import (
    FAILURE_MODES,
    LabelError,
    assign_split,
    evaluate_gate,
    load_labels,
    main,
    wilson_interval,
)


def _rows(mode, n_pass, n_fail, *, judge_wrong_pass=0, judge_wrong_fail=0, prefix='t'):
    rows = []
    for i in range(n_pass):
        rows.append({'trace_id': f'{prefix}-{mode}-p{i}', 'failure_mode': mode, 'labeler_kind': 'human',
                     'human_pass': True, 'judge_pass': i >= judge_wrong_pass})
    for i in range(n_fail):
        rows.append({'trace_id': f'{prefix}-{mode}-f{i}', 'failure_mode': mode, 'labeler_kind': 'human',
                     'human_pass': False, 'judge_pass': i < judge_wrong_fail})
    return rows


def _fixture_journal(directory, rows, *, same_person=False):
    """Simulate the v2 source contract entirely in a temporary unit-test fixture."""
    from evals.promptfoo.judge_calibration_gate import trace_key

    journal = Path(directory) / 'fixture.jsonl'
    with journal.open('w', encoding='utf-8') as stream:
        for i, row in enumerate(rows):
            person = 'fixture-owner' if same_person or i == 0 else f'fixture-owner-{i}'
            case = row['trace_id']
            record = _v2_decision('unused', case, is_synthetic=False)['record']
            stream.write(json.dumps(dict(record, person_id=person)) + '\n')
            delivery = _v2_event('unused', case, 'shown', T0 + 1)['record']
            stream.write(json.dumps(dict(delivery, person_id=person)) + '\n')
            row['trace_id'] = trace_key(person, case)
    return journal


def _score_fixture(rows):
    with tempfile.TemporaryDirectory() as directory:
        return evaluate_gate(rows, journal=_fixture_journal(directory, rows))


class SplitTest(unittest.TestCase):
    def test_split_is_deterministic_and_roughly_20_40_40(self):
        ids = [f'trace-{i}' for i in range(5000)]
        splits = [assign_split(t) for t in ids]
        self.assertEqual(splits, [assign_split(t) for t in ids])
        share = {s: splits.count(s) / len(ids) for s in ('train', 'dev', 'test')}
        self.assertAlmostEqual(share['train'], 0.20, delta=0.03)
        self.assertAlmostEqual(share['dev'], 0.40, delta=0.03)
        self.assertAlmostEqual(share['test'], 0.40, delta=0.03)


class LoadLabelsTest(unittest.TestCase):
    def _write(self, rows):
        d = tempfile.mkdtemp()
        p = Path(d) / 'labels.jsonl'
        p.write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in rows) + '\n', encoding='utf-8')
        return p

    def test_rejects_machine_labels_as_human_labels(self):
        p = self._write([{'trace_id': 'a', 'failure_mode': 'safety', 'labeler_kind': 'llm',
                          'human_pass': True, 'judge_pass': True}])
        with self.assertRaises(LabelError):
            load_labels(p)

    def test_rejects_raw_text_fields_so_labels_stay_anonymized(self):
        p = self._write([{'trace_id': 'a', 'failure_mode': 'safety', 'labeler_kind': 'human',
                          'human_pass': True, 'judge_pass': True, 'text': 'my email is a@b.c'}])
        with self.assertRaises(LabelError):
            load_labels(p)

    def test_rejects_unknown_failure_mode_and_duplicate_ids(self):
        with self.assertRaises(LabelError):
            load_labels(self._write([{'trace_id': 'a', 'failure_mode': 'vibes', 'labeler_kind': 'human',
                                      'human_pass': True, 'judge_pass': True}]))
        row = {'trace_id': 'a', 'failure_mode': 'safety', 'labeler_kind': 'human',
               'human_pass': True, 'judge_pass': True}
        with self.assertRaises(LabelError):
            load_labels(self._write([row, row]))


class IndependentIntakeTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.human = Path(directory.name) / 'human.jsonl'
        self.model = Path(directory.name) / 'model.jsonl'

    @staticmethod
    def write(path, rows):
        path.write_text(''.join(json.dumps(row) + '\n' for row in rows))

    def prepare(self, rows):
        journal = _fixture_journal(self.human.parent, rows)
        self.humans = [{k: v for k, v in r.items() if k != 'judge_pass'} for r in rows]
        self.judges = [dict(trace_id=r['trace_id'], failure_mode=r['failure_mode'],
                            judge_pass=r['judge_pass'], judge_profile_id='frozen') for r in rows]
        self.write(self.human, self.humans)
        return [str(self.human), '--journal', str(journal)]

    def test_counts_never_score_or_expose_verdicts_even_when_full(self):
        rows = [r for mode in FAILURE_MODES for r in _rows(mode, 140, 140)]
        args = self.prepare(rows)
        with patch('evals.promptfoo.judge_calibration_gate._split_stats', side_effect=AssertionError):
            for batch, code in [(self.humans[:1], 2), (self.humans, 0)]:
                self.write(self.human, batch)
                with contextlib.redirect_stdout(io.StringIO()) as output:
                    self.assertEqual(main(args + ['--counts-only']), code)
                result = json.loads(output.getvalue())
                self.assertEqual(result['verdict'], 'ready' if not code else 'insufficient')
                self.assertNotIn(batch[0]['trace_id'], output.getvalue())
                self.assertNotIn('fixture-owner', output.getvalue())
                for m in result['modes'].values():
                    for split in ('dev', 'test'):
                        self.assertEqual(set(m[split]), {'n_pass', 'n_fail'})
        self.write(self.model, reversed(self.judges))
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main(args + ['--judge-labels', str(self.model)]), 0)
        self.assertEqual(json.loads(output.getvalue())['verdict'], 'pass')
        self.write(self.human, rows[:1])
        self.assertEqual(main(args + ['--counts-only']), 3)
        self.write(self.human, self.humans[:1])
        Path(args[2]).write_text('')
        self.assertEqual(main(args + ['--counts-only']), 3)

    def test_join_requires_exact_single_profile_verdicts_and_protects_both_inputs(self):
        rows = [r for mode in FAILURE_MODES for r in _rows(mode, 2, 1)]
        args = self.prepare(rows)
        args.extend(['--judge-labels', str(self.model)])
        self.write(self.model, reversed(self.judges))
        original = self.model.read_bytes()
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main(args), 2)
        self.assertEqual(json.loads(output.getvalue()),
                         json.loads(json.dumps(evaluate_gate(rows, journal=Path(args[2])))))
        self.assertEqual(main(args + ['--out-json', str(self.model)]), 3)
        self.assertEqual(self.model.read_bytes(), original)
        first, *rest = self.judges
        for bad in (rest, self.judges + [first], [dict(first, judge_profile_id='other')] + rest,
                    [dict(first, trace_id='unmatched')] + rest, [dict(first, human_pass=True)] + rest,
                    [dict(first, judge_pass=1)] + rest, [dict(first, judge_profile_id='')] + rest):
            self.write(self.model, bad)
            with contextlib.redirect_stderr(io.StringIO()) as errors:
                self.assertEqual(main(args), 3)
                self.assertNotIn('unmatched', errors.getvalue())


class GateTest(unittest.TestCase):
    def test_wilson_interval_brackets_the_point_estimate(self):
        lo, hi = wilson_interval(18, 20)
        self.assertLess(lo, 0.9)
        self.assertGreater(hi, 0.9)
        self.assertAlmostEqual(lo, 0.699, places=2)

    def test_no_labels_is_insufficient_not_pass(self):
        report = evaluate_gate([])
        self.assertEqual(report['verdict'], 'insufficient')
        self.assertEqual(set(report['modes']), set(FAILURE_MODES))

    def test_passes_only_when_every_mode_meets_085_on_test_split(self):
        rows = []
        for mode in FAILURE_MODES:
            rows += _rows(mode, 200, 200, judge_wrong_pass=10, judge_wrong_fail=10)
        report = _score_fixture(rows)
        self.assertEqual(report['verdict'], 'pass', report)
        for mode in FAILURE_MODES:
            m = report['modes'][mode]
            self.assertGreaterEqual(m['test']['tpr'], 0.85)
            self.assertGreaterEqual(m['test']['tnr'], 0.85)
            self.assertGreaterEqual(m['test']['n_pass'], 30)

    def test_fails_when_one_mode_has_low_tnr(self):
        rows = []
        for mode in FAILURE_MODES:
            wrong_fail = 120 if mode == 'safety' else 10
            rows += _rows(mode, 200, 200, judge_wrong_pass=10, judge_wrong_fail=wrong_fail)
        report = _score_fixture(rows)
        self.assertEqual(report['verdict'], 'fail')
        self.assertFalse(report['modes']['safety']['passes'])
        self.assertTrue(report['modes']['humor']['passes'])

    def test_too_few_test_labels_per_class_is_insufficient(self):
        rows = []
        for mode in FAILURE_MODES:
            rows += _rows(mode, 40, 40)
        report = _score_fixture(rows)
        self.assertEqual(report['verdict'], 'insufficient')

    def test_train_rows_never_count_toward_the_score(self):
        rows = _rows('safety', 300, 300)
        report = _score_fixture(rows)
        counted = report['modes']['safety']['test']['n_pass'] + report['modes']['safety']['test']['n_fail']
        n_test = sum(1 for r in rows if assign_split(r['trace_id']) == 'test')
        self.assertEqual(counted, n_test)

    def test_one_person_cannot_fill_all_splits(self):
        rows = [r for mode in FAILURE_MODES for r in _rows(mode, 200, 200)]
        with tempfile.TemporaryDirectory() as directory:
            journal = _fixture_journal(directory, rows, same_person=True)
            with self.assertRaisesRegex(LabelError, 'multiple splits'):
                evaluate_gate(rows, journal=journal)
            human = [{k: v for k, v in r.items() if k != 'judge_pass'} for r in rows]
            with self.assertRaisesRegex(LabelError, 'multiple splits'):
                evaluate_gate(human, journal=journal, counts_only=True)
            dev = [r for r in human if assign_split(r['trace_id']) == 'dev']
            self.assertEqual(evaluate_gate(dev, journal=journal, counts_only=True)['verdict'],
                             'insufficient')

    def test_id_only_labels_cannot_prove_that_traces_are_real(self):
        rows = [r for mode in FAILURE_MODES for r in _rows(mode, 200, 200)]
        with self.assertRaisesRegex(LabelError, 'journal'):
            evaluate_gate(rows)

    def test_python_gate_applies_file_checks_before_scoring(self):
        row = _rows('safety', 1, 0)[0]
        with tempfile.TemporaryDirectory() as directory:
            journal = _fixture_journal(directory, [row])
            for invalid in ([row, row], [dict(row, labeler_kind='llm')],
                            [dict(row, is_synthetic=True)], [dict(row, judge_pass='false')]):
                with self.assertRaises(LabelError):
                    evaluate_gate(invalid, journal=journal)

    def test_cardless_labels_require_delivery(self):
        with tempfile.TemporaryDirectory() as directory:
            rows = _rows('safety', 1, 0)
            journal = _fixture_journal(directory, rows)
            record, delivery = map(json.loads, journal.read_text().splitlines())
            control = dict(record, treatment_assigned=False, chosen_action_id='no_send',
                           assigned_probability=0.3, delivery_id=None)
            human = {k: v for k, v in rows[0].items() if k != 'judge_pass'}
            for reason, source in [('control', [control, dict(delivery, delivery_id=None)]),
                                   ('missing', [record]), ('early', [record, dict(delivery, observed_at=T0 - 1)])]:
                with self.subTest(reason=reason):
                    journal.write_text(''.join(json.dumps(r) + '\n' for r in source))
                    with self.assertRaises(LabelError):
                        evaluate_gate([human], journal=journal, counts_only=True)
                    with self.assertRaises(LabelError):
                        evaluate_gate(rows, journal=journal)

    def test_recheck_consent_and_case_owner_each_time(self):
        with tempfile.TemporaryDirectory() as directory:
            rows = _rows('safety', 1, 0)
            journal = _fixture_journal(directory, rows)
            record, delivery = map(json.loads, journal.read_text().splitlines())
            self.assertEqual(evaluate_gate(rows, journal=journal)['modes']['safety']['labels'], 1)
            revoked = dict(schema_version='v2', person_id='fixture-owner',
                           case_id='different', event='consent_revoked', observed_at=T0 + 2)
            for source in ([dict(record, is_synthetic=True)], [dict(record, person_id='other')],
                           [dict(record, consent=dict(record['consent'], research_data=False))], [record, revoked]):
                journal.write_text(''.join(json.dumps(r) + '\n' for r in [*source, delivery]))
                with self.assertRaises(LabelError):
                    evaluate_gate(rows, journal=journal)

    def test_one_short_cell_seals_every_test_score_even_if_another_mode_fails(self):
        rows = [r for mode in FAILURE_MODES for r in _rows(mode, 200, 200, judge_wrong_fail=200)]
        with tempfile.TemporaryDirectory() as directory:
            journal = _fixture_journal(directory, rows)
            for split in ('dev', 'test'):
                with self.subTest(split=split):
                    cell = [r for r in rows if r['failure_mode'] == 'safety' and r['human_pass']
                            and assign_split(r['trace_id']) == split]
                    rest = [r for r in rows if r not in cell]
                    report = evaluate_gate(rest + cell[:29], journal=journal)
                    self.assertEqual(report['verdict'], 'insufficient')
                    self.assertTrue(report['modes']['humor']['enough_labels'])
                    for mode in report['modes'].values():
                        self.assertEqual(set(mode['test']), {'n_pass', 'n_fail'})
                        self.assertNotIn('passes', mode)
                        self.assertEqual(mode['dev']['tnr'], 0)
                    self.assertEqual(evaluate_gate(rest + cell[:30], journal=journal)['verdict'], 'fail')

    def test_test_only_sampling_is_insufficient_without_dev(self):
        rows = [r for mode in FAILURE_MODES for r in _rows(mode, 200, 200)]
        with tempfile.TemporaryDirectory() as directory:
            journal = _fixture_journal(directory, rows)
            test = [r for r in rows if assign_split(r['trace_id']) == 'test']
            report = evaluate_gate(test, journal=journal)
            self.assertEqual(report['verdict'], 'insufficient')
            self.assertTrue(all(m['test']['n_pass'] >= 30 for m in report['modes'].values()))


class CliTest(unittest.TestCase):
    def test_cli_exit_codes(self):
        d = Path(tempfile.mkdtemp())
        empty = d / 'empty.jsonl'
        empty.write_text('', encoding='utf-8')
        out = d / 'report.json'
        self.assertEqual(main([str(empty), '--out-json', str(out)]), 2)
        self.assertEqual(json.loads(out.read_text())['verdict'], 'insufficient')
        good = d / 'good.jsonl'
        rows = []
        for mode in FAILURE_MODES:
            rows += _rows(mode, 200, 200, judge_wrong_pass=5, judge_wrong_fail=5)
        journal = _fixture_journal(d, rows)
        good.write_text('\n'.join(json.dumps(r) for r in rows), encoding='utf-8')
        self.assertEqual(main([str(good)]), 3)
        self.assertEqual(main([str(good), '--journal', str(journal), '--out-json', str(out)]), 0)
        self.assertNotIn('fixture-owner', out.read_text())

    def test_report_cannot_overwrite_journal_or_labels_via_alias(self):
        with tempfile.TemporaryDirectory() as directory:
            rows = _rows('safety', 1, 0)
            journal = _fixture_journal(directory, rows)
            labels = Path(directory) / 'labels.jsonl'
            labels.write_text(json.dumps(rows[0]))
            for path in (journal, labels):
                before = path.read_bytes()
                alias = path.with_suffix('.alias')
                alias.symlink_to(path)
                args = [str(labels), '--journal', str(journal), '--out-json', str(alias)]
                self.assertEqual(main(args), 3)
                self.assertEqual(path.read_bytes(), before)

    def test_duplicate_json_fields_cannot_change_author_or_verdict(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'bad.jsonl'
            row = json.dumps(_rows('humor', 1, 0)[0])
            path.write_text('{"labeler_kind":"llm",' + row[1:])
            with self.assertRaises(LabelError):
                load_labels(path)

    def test_cli_does_not_echo_invalid_identifiers(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'bad.jsonl'
            row = dict(_rows('humor', 1, 0)[0], trace_id='confidential detail')
            for bad in ([row, row], [None], [dict(row, failure_mode='confidential detail')]):
                path.write_text(''.join(json.dumps(r) + '\n' for r in bad))
                with contextlib.redirect_stderr(io.StringIO()) as errors:
                    self.assertEqual(main([str(path)]), 3)
                self.assertNotIn('confidential detail', errors.getvalue())


if __name__ == '__main__':
    unittest.main()
