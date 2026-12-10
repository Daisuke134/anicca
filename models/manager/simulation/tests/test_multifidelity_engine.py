"""Superpowers TDD suite for Spec 2: Adaptive Multi-fidelity Manager Probability Engine.

Covers hard verification gates G1-G4 from
docs/superpowers/specs/2026-12-10-adaptive-multifidelity-sim-engine.md.
"""
import math
import unittest

from models.manager.simulation.factorial_society import (
    InterventionPolicy,
    compare_interventions,
    gini_coefficient,
    run_factorial_experiment,
)
from models.manager.simulation.multifidelity import (
    AdaptiveMultiFidelityEngine,
    PchipSurface,
)


def _steep_social_tipping_oracle(slice_key, x):
    """Realistic steep off-center tipping-point response surface (models viral social proof).

    At uniform 5-point linear interpolation ({0, .25, .5, .75, 1}), this curve exhibits
    >5pt MAE and >12pt max error on midpoints {.125, .375, .625, .875}, mirroring the
    5.36pt MAE / 13.79pt max error measured on real Manager forward passes.
    """
    persona, order, intervention = slice_key
    shift = 0.56 if persona == 'social_sensitive' else 0.58
    if order == 'reversed':
        shift += 0.02
    if intervention == 'mindful_nudge':
        return 0.45 + 0.15 / (1.0 + math.exp(-8.0 * (x - 0.5)))
    return 0.12 + 0.78 / (1.0 + math.exp(-28.0 * (x - shift)))


class Gate1BoundsAndKnotExactnessTest(unittest.TestCase):
    def test_pchip_reproduces_knots_and_never_overshoots_unit_interval(self):
        xs = [0.0, 0.25, 0.5, 0.75, 1.0]
        # Extreme step-like social tipping curve that causes cubic splines to overshoot
        ys = [0.0, 0.01, 0.99, 1.0, 1.0]
        surf = PchipSurface(xs, ys)

        for x, y in zip(xs, ys):
            self.assertAlmostEqual(surf.evaluate(x), y, places=9)

        # Dense grid check: strictly within [0, 1] and monotone non-decreasing
        prev = -1.0
        for i in range(101):
            x = i / 100.0
            val = surf.evaluate(x)
            self.assertGreaterEqual(val, 0.0)
            self.assertLessEqual(val, 1.0)
            self.assertGreaterEqual(val + 1e-12, prev)
            prev = val


class Gate2MultiFidelityAccuracyVsLinearBaselineTest(unittest.TestCase):
    def test_adaptive_engine_beats_5pt_linear_baseline_within_budget(self):
        call_log = []

        def tracked_oracle(slice_key, x):
            call_log.append((slice_key, round(x, 9)))
            return _steep_social_tipping_oracle(slice_key, x)

        engine = AdaptiveMultiFidelityEngine(
            oracle_fn=tracked_oracle,
            initial_grid=(0.0, 0.25, 0.5, 0.75, 1.0),
            target_tol=0.015,
            max_oracle_calls=11,
        )
        slice_key = ('social_sensitive', 'normal', 'none')
        engine.refine_slice(slice_key)

        # Zero duplicate oracle calls
        self.assertEqual(len(call_log), len(set(call_log)))
        self.assertLessEqual(engine.slice_oracle_calls(slice_key), 11)

        # Audit against held-out midpoints without leaking them into surrogate
        audit = engine.audit_surface(
            slice_key,
            test_points=(0.125, 0.375, 0.625, 0.875),
            true_oracle_fn=_steep_social_tipping_oracle,
        )
        # Confirm baseline linear interpolation really fails (>5pt MAE / >12pt max error)
        self.assertGreater(audit['linear_baseline_mae'], 0.05)
        self.assertGreater(audit['linear_baseline_max_error'], 0.12)

        # Confirm adaptive multi-fidelity engine meets hard accuracy gates (<1.5pt MAE, <3pt max)
        self.assertLess(audit['mae'], 0.015)
        self.assertLess(audit['max_error'], 0.03)


class Gate3OnlineFallbackAndDeterminismTest(unittest.TestCase):
    def test_online_fallback_caches_and_prevents_repeat_oracle_calls(self):
        calls = {'count': 0}

        def counted_oracle(slice_key, x):
            calls['count'] += 1
            return _steep_social_tipping_oracle(slice_key, x)

        # Coarse 3-point grid with strict fallback tolerance
        engine = AdaptiveMultiFidelityEngine(
            oracle_fn=counted_oracle,
            initial_grid=(0.0, 0.5, 1.0),
            target_tol=0.01,
            fallback_tol=0.02,
            max_oracle_calls=8,
        )
        slice_key = ('social_sensitive', 'normal', 'none')
        # First query at 0.62 should warm-start (3 calls) + trigger fallback (1 call)
        p1 = engine.predict(slice_key, 0.62)
        after_first = calls['count']
        self.assertGreaterEqual(after_first, 4)

        # Exact same query must hit cache with 0 additional oracle calls
        p2 = engine.predict(slice_key, 0.62)
        self.assertEqual(calls['count'], after_first)
        self.assertAlmostEqual(p1, p2, places=9)


class Gate4FactorialAndCounterfactualInterventionTest(unittest.TestCase):
    def test_factorial_2x2_decomposition_and_crn_intervention_uplift(self):
        engine = AdaptiveMultiFidelityEngine(
            oracle_fn=_steep_social_tipping_oracle,
            initial_grid=(0.0, 0.25, 0.5, 0.75, 1.0),
            target_tol=0.015,
            max_oracle_calls=11,
        )

        # Bit-exact determinism across identical seeds
        r1 = run_factorial_experiment(
            engine=engine,
            n_seeds=8,
            n_events=250,
            n_items=10,
            base_seed=42,
        )
        r2 = run_factorial_experiment(
            engine=engine,
            n_seeds=8,
            n_events=250,
            n_items=10,
            base_seed=42,
        )
        self.assertEqual(r1, r2)

        # Check exact 2x2 factorial algebraic identities
        c = r1['conditions']
        expected_info_dl = ((c['B']['download_rate'] - c['A']['download_rate']) + (c['D']['download_rate'] - c['C']['download_rate'])) / 2.0
        expected_exp_gini = ((c['C']['gini'] - c['A']['gini']) + (c['D']['gini'] - c['B']['gini'])) / 2.0
        self.assertAlmostEqual(r1['effects']['info_download_rate'], expected_info_dl, places=9)
        self.assertAlmostEqual(r1['effects']['exposure_gini'], expected_exp_gini, places=9)

        # Popularity-weighted exposure must meaningfully increase Gini concentration (> +0.05)
        self.assertGreater(r1['effects']['exposure_gini'], 0.05)
        # Popularity info must shift download rate positively on this viral-tipping surface
        self.assertGreater(r1['effects']['info_download_rate'], 0.02)

        # Counterfactual intervention do(a): diversity boost reduces Gini concentration vs baseline
        baseline = InterventionPolicy(name='status_quo', exposure_temperature=1.0, info_blend=1.0, intervention_id='none')
        treatment = InterventionPolicy(name='diversity_boost', exposure_temperature=0.2, info_blend=1.0, intervention_id='none')
        comp = compare_interventions(
            engine=engine,
            baseline_policy=baseline,
            treatment_policy=treatment,
            n_seeds=12,
            n_events=300,
            n_items=10,
            base_seed=100,
        )
        # Negative Gini delta means less concentration (more diverse market)
        self.assertLess(comp['gini_delta_mean'], -0.05)
        self.assertLess(comp['gini_delta_ci95'][1], 0.0)
        self.assertEqual(comp['n_seeds'], 12)

    def test_gini_edge_cases(self):
        self.assertAlmostEqual(gini_coefficient([0, 0, 0]), 0.0)
        self.assertAlmostEqual(gini_coefficient([5, 5, 5, 5]), 0.0)
        self.assertGreater(gini_coefficient([100, 0, 0, 0]), 0.7)


if __name__ == '__main__':
    unittest.main()
