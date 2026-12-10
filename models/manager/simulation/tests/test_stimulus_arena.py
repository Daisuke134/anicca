"""TDD tests for T-C0: Stimulus Arena (A/B/C -> CRN Twin Simulation -> Best B)."""
import unittest

from models.manager.simulation.stimulus_arena import (
    StimulusCandidate,
    TwinPersona,
    run_stimulus_arena,
)


class StimulusArenaTest(unittest.TestCase):
    def test_selects_best_passing_candidate_under_crn_with_clipped_propensity(self):
        twins = [TwinPersona(twin_id=f't{i}', sensitivity=0.2 * i) for i in range(5)]
        candidates = [
            StimulusCandidate('A', 'oogiri', 'ちょっと地味だけど無難なボケ'),
            StimulusCandidate('B', 'oogiri', '深夜の冷蔵庫を開けた瞬間の静寂あるある'),
            StimulusCandidate('C', 'oogiri', 'As an AI language model, **here is a joke**'),
        ]

        def react_fn(twin, cand, seed):
            if cand.candidate_id == 'B':
                return {'benefit': 0.85, 'laugh_prob': 0.80, 'share_prob': 0.65, 'seed_used': seed}
            if cand.candidate_id == 'A':
                return {'benefit': 0.35, 'laugh_prob': 0.30, 'share_prob': 0.15, 'seed_used': seed}
            return {'benefit': 0.99, 'laugh_prob': 0.99, 'share_prob': 0.99, 'seed_used': seed}

        res = run_stimulus_arena(candidates, twins, react_fn, base_seed=42)
        # C is filtered out by quality gate (AI cliche + markdown bold), B beats A
        self.assertEqual(res['winner_id'], 'B')
        self.assertGreaterEqual(res['propensity'], 0.05)
        self.assertLessEqual(res['propensity'], 0.95)
        self.assertFalse(res['candidates']['C']['quality_pass'])


if __name__ == '__main__':
    unittest.main()
