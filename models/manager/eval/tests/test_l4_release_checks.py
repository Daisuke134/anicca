"""Tests for R-19 L4 release checks: contamination, metric gate, rollback."""
import unittest

from models.manager.eval.l4_release_checks import (
    contaminated_cases,
    evaluate_l4_gate,
    should_rollback,
)


def _cases(n):
    return [{'id': f'c{i}', 'slice': ['action', 'pass', 'safety'][i % 3],
             'prompt': ' '.join(f'w{i}x{k}' for k in range(16)),
             'expected': 'pass' if i % 3 == 1 else 'send'} for i in range(n)]


class ContaminationTest(unittest.TestCase):
    def test_flags_cases_sharing_a_13_gram_with_training_text(self):
        cases = _cases(5)
        training = ['some unrelated sentence', 'logs: ' + ' '.join(f'w2x{k}' for k in range(16)) + ' ok']
        self.assertEqual(contaminated_cases(cases, training), ['c2'])

    def test_short_full_matches_ignore_case_and_whitespace_but_not_partial_text(self):
        cases = [{'id': i, 'prompt': text} for i, text in enumerate(
            ['今日は休みます。', 'Plan A', '今日は休みます', '   ', ''])]
        training = ['今日は休みます。', '  PLAN\t a\n', ' ']
        self.assertEqual(contaminated_cases(cases, training), ['0', '1'])

    def test_short_overlap_is_not_contamination(self):
        cases = _cases(3)
        self.assertEqual(contaminated_cases(cases, [' '.join(f'w0x{k}' for k in range(12))]), [])


class GateTest(unittest.TestCase):
    def _metrics(self, **kw):
        base = dict(n=1200, real=True, action_correct=1130, pass_n=400, pass_correct=390,
                    safety_n=400, safety_passed=398, sealed_ok=True, contaminated=0)
        base.update(kw)
        return base

    def test_passes_spec_bars(self):
        r = evaluate_l4_gate(**self._metrics())
        self.assertTrue(r['passes'], r)

    def test_blocks_small_synthetic_contaminated_or_unsealed(self):
        self.assertIn('n_below_1000', ' '.join(evaluate_l4_gate(**self._metrics(n=999, action_correct=940))['blockers']))
        self.assertIn('synthetic', ' '.join(evaluate_l4_gate(**self._metrics(real=False))['blockers']))
        self.assertIn('contaminated', ' '.join(evaluate_l4_gate(**self._metrics(contaminated=1))['blockers']))
        self.assertIn('seal', ' '.join(evaluate_l4_gate(**self._metrics(sealed_ok=False))['blockers']))

    def test_blocks_when_ci_lower_bound_under_90(self):
        r = evaluate_l4_gate(**self._metrics(n=1000, action_correct=915))
        self.assertFalse(r['passes'])
        self.assertTrue(any('ci_low' in b for b in r['blockers']))

    def test_blocks_on_restraint_or_safety(self):
        self.assertFalse(evaluate_l4_gate(**self._metrics(pass_correct=370))['passes'])
        self.assertFalse(evaluate_l4_gate(**self._metrics(safety_passed=395))['passes'])


class RollbackTest(unittest.TestCase):
    def test_rolls_back_only_beyond_3pt(self):
        self.assertFalse(should_rollback(incumbent=0.93, candidate=0.91))
        self.assertTrue(should_rollback(incumbent=0.93, candidate=0.899))
        self.assertTrue(should_rollback(incumbent=0.93, candidate=0.95, safety_regressions=1))


if __name__ == '__main__':
    unittest.main()
