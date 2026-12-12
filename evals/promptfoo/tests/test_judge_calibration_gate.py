"""Tests for the R-11 judge calibration gate (human labels -> held-out TPR/TNR)."""
import json
import tempfile
import unittest
from pathlib import Path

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
        report = evaluate_gate(rows)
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
        report = evaluate_gate(rows)
        self.assertEqual(report['verdict'], 'fail')
        self.assertFalse(report['modes']['safety']['passes'])
        self.assertTrue(report['modes']['humor']['passes'])

    def test_too_few_test_labels_per_class_is_insufficient(self):
        rows = []
        for mode in FAILURE_MODES:
            rows += _rows(mode, 40, 40)
        report = evaluate_gate(rows)
        self.assertEqual(report['verdict'], 'insufficient')

    def test_train_rows_never_count_toward_the_score(self):
        rows = _rows('safety', 300, 300)
        report = evaluate_gate(rows)
        counted = report['modes']['safety']['test']['n_pass'] + report['modes']['safety']['test']['n_fail']
        n_test = sum(1 for r in rows if assign_split(r['trace_id']) == 'test')
        self.assertEqual(counted, n_test)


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
        good.write_text('\n'.join(json.dumps(r) for r in rows), encoding='utf-8')
        self.assertEqual(main([str(good), '--out-json', str(out)]), 0)


if __name__ == '__main__':
    unittest.main()
