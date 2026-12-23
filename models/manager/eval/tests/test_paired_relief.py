import unittest
from models.manager.eval.paired_relief import change, river_policy, summarize
from models.manager.ontology.taxonomy import validate_decision_taxonomy
from models.manager.product.decision_records import _validate_v2_record


class Relief(unittest.TestCase):
    def test_shared_surface_and_policy(self):
        policy = river_policy()
        for surface in ('game', 'twitch', 'comedy_room', 'chat', 'home', 'push', 'poyo_tap'):
            self.assertTrue(validate_decision_taxonomy(
                suffering_state='rumination', surface=surface, intervention='mindful_pause',
                outcome_channel='participant_benefit')['valid'])
            for arm, template in policy['decisions'].items():
                _validate_v2_record(dict(template, surface=surface, case_id='trial',
                                         delivery_id='trial' if arm == 'play' else None,
                                         decision_point_at=100))
        self.assertEqual(policy['probability_play'], .5)
        self.assertTrue(all(b['is_synthetic'] for b in policy['branches']))

    def test_missing_harm_and_selection(self):
        self.assertEqual(change(4, 0), 4)
        self.assertEqual(change(1, 4), -3)
        self.assertIsNone(change(0, None))
        with self.assertRaises(ValueError):
            change(True, 1)
        def sample(arm, end):
            return dict(arm=arm, pull=2, distress=2, pull_after=end, distress_after=end)
        result = summarize([sample('play', 0), sample('play', 3), sample('wait', None)])
        self.assertEqual(result['play']['pull']['worse'], 1)
        self.assertEqual(result['wait']['missing'], 1)
        self.assertIsNone(result['difference']['pull'])
        self.assertIsNone(summarize([])['play']['pull']['mean_change'])
        self.assertEqual(summarize([sample('play', 1),sample('wait', 3)])['difference']['pull'], 2)

    def test_same_margins_can_hide_opposite_directions(self):
        def pair(arm, pull, distress):
            return dict(arm=arm, pull=2, distress=2, pull_after=pull, distress_after=distress)

        result = summarize([pair('play', 1, 3), pair('play', 3, 1),
                            pair('wait', 1, 1), pair('wait', 3, 3)])
        for field in ('pull', 'distress'):
            self.assertEqual(result['play'][field], result['wait'][field])
            self.assertEqual(result['difference'][field], 0)
        self.assertEqual(result['play']['joint'], dict(
            both_better=0, any_worse=2, pull_better_distress_worse=1, distress_better_pull_worse=1))
        self.assertEqual(result['wait']['joint'], dict(
            both_better=1, any_worse=1, pull_better_distress_worse=0, distress_better_pull_worse=0))

        partial = summarize([pair('play', 2, 3), pair('play', 1, 2),
                             pair('play', 2, 2), pair('wait', None, 3)])
        self.assertIsNone(partial['wait']['joint'])
        self.assertIsNone(summarize([])['play']['joint'])
        self.assertEqual(partial['play']['joint'], dict(
            both_better=0, any_worse=1, pull_better_distress_worse=0, distress_better_pull_worse=0))
