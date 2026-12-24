from copy import deepcopy
from pathlib import Path
import unittest

from models.manager.eval import collective_risk as c


class GroupTest(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(group=str(g), player=str(p), round=str(r), actions=str((p+r) % 3 * 2))
                     for g in range(12) for r in range(1,11) for p in range(6)]

    def test_incomplete_inputs(self):
        for bad in [self.rows[1:], self.rows + self.rows[:1],
                    [dict(self.rows[0], actions='1')] + self.rows[1:]]:
            with self.assertRaises(ValueError):
                c.groups(bad)
        with self.assertRaises(ValueError):
            c.read(Path(__file__))

    def test_counterfactual_future_cannot_change_model_inputs(self):
        x = c.groups(self.rows)
        y = c.groups([dict(r, actions='0', gender='ignored', age='ignored', success='1')
                      if int(r['round']) >= 6 else r for r in self.rows])
        self.assertNotEqual(x, y)
        self.assertEqual([c.prompt(h) for h,_ in x], [c.prompt(h) for h,_ in y])
        self.assertEqual(c.judge(x,0), c.judge(y,0))

    def test_held_out_team_never_fits_its_judge(self):
        x = c.groups(self.rows)
        y = deepcopy(x)
        y[0] = ([[0]*6 for _ in range(5)], [0]*6)
        self.assertEqual(c.judge(x,0), c.judge(y,0))
        self.assertNotEqual(c.judge(x,1), c.judge(y,1))

    def test_exact_replay_is_indistinguishable(self):
        x = c.groups(self.rows)
        truth = [r for _,r in x]
        result = c.evaluate(x, truth, 'test')
        self.assertEqual(result['correct'], 72)
        self.assertEqual(result['mae'], 0)
        self.assertEqual(result['blind']['ties'], 12)
        self.assertEqual(result['blind']['fooled'], .5)
        self.assertEqual(c.compare(x, truth, truth)['ci95'], [0,0])
        for bad in [truth[:-1], [[0]*5]+truth[1:], [[False]*6]+truth[1:], [[6]*6]+truth[1:]]:
            with self.assertRaises(ValueError):
                c.evaluate(x, bad, 'test')

    def test_mirrored_scores_and_group_errors(self):
        x = [([[0]*6 for _ in range(5)], [0]*6) for _ in range(12)]
        r = c.evaluate(x, [[2]*6 for _ in range(12)], 'constant')
        self.assertEqual(r['blind']['fooled'], 0)
        self.assertEqual(r['blind']['mirrored'], 0)
        self.assertEqual(r['mae'], 2)
        self.assertEqual(r['total_mae'], 12)
        self.assertEqual(r['correct'], 0)
