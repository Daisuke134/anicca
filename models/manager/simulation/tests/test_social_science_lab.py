import unittest

from models.manager.simulation.social_science_lab import (
    EXPERIMENT_REGISTRY,
    generate_society_population,
    run_all_social_science_experiments,
)


class TestSocialScienceLab(unittest.TestCase):
    def test_population_is_heterogeneous_and_deterministic(self):
        pop_a = generate_society_population(50, seed=42)
        pop_b = generate_society_population(50, seed=42)
        self.assertEqual(pop_a, pop_b)
        conformities = {round(a.conformity, 3) for a in pop_a}
        self.assertGreater(len(conformities), 20)

    def test_all_nine_experiments_replicate_human_direction_and_band(self):
        report = run_all_social_science_experiments(n_seeds=16)
        summary = report['summary']
        self.assertEqual(summary['total_experiments'], 9)
        self.assertEqual(len(EXPERIMENT_REGISTRY), 9)
        self.assertEqual(
            summary['direction_replicated'],
            9,
            f"Not all experiments replicated direction: {report['experiments']}",
        )
        self.assertEqual(
            summary['human_band_replicated'],
            9,
            f"Not all experiments landed in human benchmark band: {report['experiments']}",
        )
        self.assertEqual(summary['variance_collapse_warnings'], 0)
        for exp in report['experiments']:
            self.assertEqual(
                exp['provenance'],
                'synthetic_agent_simulation_benchmarked_against_published_human_literature',
            )

    def test_discipline_filter(self):
        psych = run_all_social_science_experiments(n_seeds=8, disciplines=['psychology'])
        self.assertEqual(psych['summary']['total_experiments'], 3)
        self.assertTrue(all(e['discipline'] == 'psychology' for e in psych['experiments']))


if __name__ == '__main__':
    unittest.main()
