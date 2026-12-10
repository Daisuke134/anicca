"""TDD tests for T-B2 (Personal Causal Graph) and T-B3 (Social Influence Graph)."""
import unittest

from models.manager.graph.personal_graph import TemporalPersonalGraph
from models.manager.graph.social_graph import SocialInfluenceGraph


class PersonalAndSocialGraphTest(unittest.TestCase):
    def test_temporal_personal_graph_time_decay_and_zero_pii_export(self):
        g = TemporalPersonalGraph(half_life_hours=24.0)
        g.record_transition(
            state='rumination',
            intervention='breath_reset',
            benefit=0.80,
            hours_ago=2.0,
        )
        g.record_transition(
            state='rumination',
            intervention='breath_reset',
            benefit=-0.50,
            hours_ago=240.0,
        )
        g.record_transition(
            state='rumination',
            intervention='cognitive_reframe',
            benefit=0.20,
            hours_ago=2.0,
        )
        # Recent positive edge dominates decayed old negative edge
        est_breath = g.expected_benefit('rumination', 'breath_reset')
        est_reframe = g.expected_benefit('rumination', 'cognitive_reframe')
        self.assertGreater(est_breath, est_reframe)

        exported = g.export_zero_pii_summary()
        self.assertEqual(exported['edge_count'], 3)
        self.assertNotIn('email', str(exported).lower())

    def test_social_influence_graph_separates_info_and_exposure_edges(self):
        sg = SocialInfluenceGraph()
        sg.add_node('twin_0', prior_belief=0.2)
        sg.add_node('twin_1', prior_belief=0.1)
        sg.add_node('twin_2', prior_belief=0.1)
        sg.add_edge('twin_0', 'twin_1', edge_type='information', weight=0.6)
        sg.add_edge('twin_0', 'twin_2', edge_type='exposure', weight=0.8)

        with self.assertRaises(ValueError):
            sg.add_edge('twin_1', 'twin_2', edge_type='unknown', weight=0.5)

        step1 = sg.propagate(
            seed_adoption={'twin_0': 1.0},
            steps=1,
            info_gain=0.5,
            exposure_gain=0.2,
        )
        self.assertGreater(step1['twin_1'], 0.1)
        self.assertGreater(step1['twin_2'], 0.1)


if __name__ == '__main__':
    unittest.main()
