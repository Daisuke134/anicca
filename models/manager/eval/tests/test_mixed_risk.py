import unittest
from models.manager.eval import mixed_risk as m


class MixedInputs(unittest.TestCase):
    def fixture(self):
        return [dict(group=str(i), player=str(j), round=str(t),
                     actions=str(2*((t+j+(i // (3**(t-1)))%3)%3)), human="private", age="private")
                for i in range(16) for j in range(6) for t in range(1, 6)]

    def test_no_future_rounds_or_roles(self):
        data = self.fixture()
        x = m.inputs(data)
        self.assertEqual(x, m.inputs(data + [dict(round="6")]))
        self.assertNotIn("private", str(x))
        self.assertEqual(len(x), 16)
        self.assertIn("three humans", m.prompt(x[0]))
        self.assertNotIn("Six humans", m.prompt(x[0]))

    def test_permutation_consistent_across_rounds(self):
        self.assertGreater(len({tuple(m.order(i)) for i in range(16)}), 1)
        for i, history in enumerate(m.inputs(self.fixture())):
            for t in range(1, 6):
                self.assertEqual(history[t-1], [2*((t+j+(i // (3**(t-1)))%3)%3) for j in m.order(i)])

    def test_incomplete_or_repeated_row(self):
        data = self.fixture()
        for invalid in (data[:-1], data + [data[0]]):
            with self.assertRaises(ValueError):
                m.inputs(invalid)

    def test_reject_identical_histories_and_boolean_actions(self):
        with self.assertRaises(ValueError):
            m.validate([[[0]*6]*5]*16)
        x = m.inputs(self.fixture())
        x[3][1][0] = False
        with self.assertRaises(ValueError):
            m.validate(x)


class MixedScores(unittest.TestCase):
    def test_error_metrics_and_disjoint_roles(self):
        from models.manager.eval import mixed_risk_score as s
        truth = [[0, 2, 4, 0, 2, 4]]
        predicted = [[4, 2, 0, 0, 0, 0]]
        role = [[True, True, True, False, False, False]]
        human = s.evaluate(truth, predicted, role, True)
        agent = s.evaluate(truth, predicted, role, False)
        self.assertEqual(human["mae"], 8 / 3)
        self.assertEqual(human["trio_total_mae"], 0)
        self.assertEqual(human["wasserstein"], 0)
        self.assertEqual(human["correct"], 1)
        self.assertEqual(agent["mae"], 2)
        self.assertEqual(agent["trio_total_mae"], 6)
        self.assertEqual(agent["wasserstein"], 2)

    def test_shrink_only_from_last_move(self):
        from models.manager.eval import mixed_risk_score as s
        self.assertEqual(s.shrink([0, 0, 4, 4, 2, 2], [0, 2, 0, 4, 0, 4]), [0, 2, 2, 4, 2, 2])

    def test_interval_resamples_groups_not_seats(self):
        from models.manager.eval import mixed_risk_score as s
        differences = [-2.0, 2.0] * 8
        self.assertEqual(s.interval(differences), s.interval(differences))
        self.assertEqual(s.interval([1.0]*16), [1.0, 1.0])
        with self.assertRaises(ValueError):
            s.interval([0]*48)

    def test_receipt_checks(self):
        from models.manager.eval import mixed_risk_score as s
        x = m.inputs(MixedInputs().fixture())
        args = dict(source=m.SOURCE, base=m.cr.BASE, adapter=m.cr.ADAPTER, runtime="0.3.38",
                    prompts=m.fingerprint(x), forecasts=[[2]*6]*16)
        self.assertEqual(s.check_receipt(args, x, m.cr.ADAPTER), args["forecasts"])
        for key, bad in (("source", "x"), ("adapter", None), ("forecasts", [[False]*6]*16),
                         ("forecasts", [[2]*6]*15), ("runtime", "0.1"), ("prompts", "x")):
            with self.assertRaises(ValueError):
                s.check_receipt(dict(args, **{key:bad}), x, m.cr.ADAPTER)
        with self.assertRaises(ValueError):
            s.check_receipt(args, x[::-1], m.cr.ADAPTER)
