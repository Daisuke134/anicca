"""Superpowers TDD suite for Spec 3: Doubly-Robust Off-Policy Evaluator & Selector.

Covers hard verification gates G1-G3 from
docs/superpowers/specs/2026-12-10-dr-offpolicy-selector.md.
"""
import math
import random
import unittest

from models.manager.eval.dr_offpolicy import (
    estimate_binary_ate,
    evaluate_policy_promotion,
)
from models.manager.eval.selector import select_intervention


def _make_dgp_cases(
    n=400,
    *,
    true_mu0=0.30,
    true_ate=0.18,
    p_send=0.70,
    pred_bias=0.0,
    is_synthetic=False,
    seed=42,
    include_benefit=True,
):
    rng = random.Random(seed)
    cases = []
    for i in range(n):
        # Heterogeneous context shift
        ctx = (i % 5 - 2) * 0.04
        mu0 = max(0.05, min(0.90, true_mu0 + ctx))
        mu1 = max(0.05, min(0.95, mu0 + true_ate))
        treated = rng.random() < p_send
        y = 1.0 if rng.random() < (mu1 if treated else mu0) else 0.0
        cases.append({
            'case_id': f'case-{i}',
            'treatment_assigned': treated,
            'assigned_probability': p_send if treated else (1.0 - p_send),
            'chosen_action_id': 'cand_a' if treated else 'no_send',
            'candidate_ids': ['cand_a', 'cand_b'],
            'candidate_probabilities': {'cand_a': 0.7, 'cand_b': 0.3},
            'sim_predictions': {
                'cand_a': max(0.0, min(1.0, mu1 + pred_bias)),
                'cand_b': max(0.0, min(1.0, mu1 - 0.05 + pred_bias)),
                'no_send': max(0.0, min(1.0, mu0 + pred_bias)),
            },
            'proximal_engagement': y,
            'participant_benefit': y if include_benefit else None,
            'outcome_status': 'responded_in_window' if treated else 'control_observed',
            'is_synthetic': is_synthetic,
        })
    return cases


class Gate1DoubleRobustnessTest(unittest.TestCase):
    def test_dr_recovers_true_ate_under_biased_model_and_reduces_variance(self):
        # Biased sim_predictions (+0.25 bias), exact propensities -> DR remains unbiased
        biased_cases = _make_dgp_cases(n=600, true_ate=0.20, pred_bias=0.25, seed=7)
        res_biased = estimate_binary_ate(biased_cases, target_metric='participant_benefit', seed=7)
        self.assertEqual(res_biased['n_used'], 600)
        self.assertAlmostEqual(res_biased['dr_ate'], 0.20, delta=0.06)
        self.assertGreater(res_biased['effective_sample_size'], 200.0)

        # Accurate sim_predictions -> DR has smaller error than naive IPW across seeds
        dr_errors = []
        ipw_errors = []
        for s in range(10):
            c = _make_dgp_cases(n=200, true_ate=0.15, pred_bias=0.0, seed=100 + s)
            r = estimate_binary_ate(c, target_metric='participant_benefit', seed=100 + s)
            dr_errors.append(abs(r['dr_ate'] - 0.15))
            ipw_errors.append(abs(r['ipw_ate'] - 0.15))
        self.assertLess(sum(dr_errors) / len(dr_errors), sum(ipw_errors) / len(ipw_errors))


class Gate2PromotionGateAndMetricSeparationTest(unittest.TestCase):
    def test_synthetic_cases_never_trigger_promote_and_real_cases_gate_correctly(self):
        # 200 synthetic cases with huge +0.40 uplift MUST still HOLD
        synth = _make_dgp_cases(n=200, true_ate=0.40, is_synthetic=True, seed=1)
        verdict_synth = evaluate_policy_promotion(synth, target_metric='participant_benefit', min_real_cases=100)
        self.assertEqual(verdict_synth['verdict'], 'HOLD')
        self.assertEqual(verdict_synth['reason'], 'insufficient_real_cases')
        self.assertEqual(verdict_synth['n_real_used'], 0)
        self.assertEqual(verdict_synth['n_synthetic_ignored'], 200)

        # 150 real cases with engagement=1.0 but participant_benefit=None MUST HOLD on benefit metric
        no_benefit = _make_dgp_cases(n=150, true_ate=0.35, is_synthetic=False, include_benefit=False, seed=2)
        verdict_no_ben = evaluate_policy_promotion(no_benefit, target_metric='participant_benefit', min_real_cases=100)
        self.assertEqual(verdict_no_ben['verdict'], 'HOLD')
        self.assertEqual(verdict_no_ben['n_real_used'], 0)

        # 200 real cases with strong positive benefit uplift -> PROMOTE
        good_real = _make_dgp_cases(n=200, true_ate=0.25, is_synthetic=False, seed=3)
        verdict_promote = evaluate_policy_promotion(good_real, target_metric='participant_benefit', min_real_cases=100)
        self.assertEqual(verdict_promote['verdict'], 'PROMOTE')
        self.assertGreater(verdict_promote['dr_ci95'][0], 0.0)

        # 200 real cases with harmful negative uplift -> REJECT
        bad_real = _make_dgp_cases(n=200, true_mu0=0.60, true_ate=-0.25, is_synthetic=False, seed=4)
        verdict_reject = evaluate_policy_promotion(bad_real, target_metric='participant_benefit', min_real_cases=100)
        self.assertEqual(verdict_reject['verdict'], 'REJECT')
        self.assertLess(verdict_reject['dr_ci95'][1], 0.0)


class Gate3PropensityPreservingSelectorTest(unittest.TestCase):
    def test_selector_preserves_propensity_bounds_and_prefers_high_uplift(self):
        sim_preds = {'cand_a': 0.78, 'cand_b': 0.45, 'cand_c': 0.30, 'no_send': 0.35}
        cands = ['cand_a', 'cand_b', 'cand_c']

        rng = random.Random(123)
        chosen_counts = {'cand_a': 0, 'cand_b': 0, 'cand_c': 0, 'no_send': 0}
        for _ in range(300):
            dec = select_intervention(sim_preds, cands, rng=rng)
            self.assertEqual(dec['policy_mode'], 'stochastic')
            self.assertGreaterEqual(dec['assigned_probability'], 0.05)
            self.assertLessEqual(dec['assigned_probability'], 0.95)
            self.assertAlmostEqual(sum(dec['candidate_probabilities'].values()), 1.0, places=9)
            for cid in cands:
                self.assertGreater(dec['candidate_probabilities'][cid], 0.0)
            chosen_counts[dec['chosen_action_id']] += 1

        # High-uplift cand_a must dominate other candidates while no_send still gets explored
        self.assertGreater(chosen_counts['cand_a'], chosen_counts['cand_b'])
        self.assertGreater(chosen_counts['cand_a'], chosen_counts['cand_c'])
        self.assertGreater(chosen_counts['no_send'], 0)

        # Negative uplift for all candidates -> p_send drops near lower bound (still >= 0.05)
        bad_preds = {'cand_a': 0.10, 'cand_b': 0.05, 'no_send': 0.80}
        dec_bad = select_intervention(bad_preds, ['cand_a', 'cand_b'], rng=random.Random(1))
        p_send_bad = dec_bad['assigned_probability'] if dec_bad['treatment_assigned'] else (1.0 - dec_bad['assigned_probability'])
        self.assertGreaterEqual(p_send_bad, 0.05)
        self.assertLess(p_send_bad, 0.25)


if __name__ == '__main__':
    unittest.main()
