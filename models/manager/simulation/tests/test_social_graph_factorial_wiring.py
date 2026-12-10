"""Superpowers TDD test for T-B3 wiring: SocialInfluenceGraph -> factorial_society CRN."""
import unittest

from models.manager.graph.social_graph import SocialInfluenceGraph
from models.manager.simulation.factorial_society import simulate_graph_intervention_crn


class SocialGraphFactorialWiringTest(unittest.TestCase):
    def test_decomposes_info_vs_exposure_uplift_on_social_graph(self):
        sg = SocialInfluenceGraph()
        for idx in range(4):
            sg.add_node(f'twin_{idx}', prior_belief=0.10)
        sg.add_edge('twin_0', 'twin_1', edge_type='information', weight=0.8)
        sg.add_edge('twin_0', 'twin_2', edge_type='exposure', weight=0.8)
        sg.add_edge('twin_1', 'twin_3', edge_type='information', weight=0.6)

        res = simulate_graph_intervention_crn(
            graph=sg,
            baseline_seed_adoption={'twin_0': 0.2},
            treatment_seed_adoption={'twin_0': 0.9},
            steps=2,
            info_gain=0.5,
            exposure_gain=0.3,
        )
        self.assertGreater(res['treatment_mean_adoption'], res['baseline_mean_adoption'])
        self.assertGreater(res['uplift_mean'], 0.0)
        self.assertGreater(res['info_only_uplift'], 0.0)
        self.assertGreater(res['exposure_only_uplift'], 0.0)


if __name__ == '__main__':
    unittest.main()
