import unittest
from models.manager.eval.pressure_replay import cases, run, report, compare


class PressureReplayTest(unittest.TestCase):
    def setUp(self):
        self.tasks = cases(list(range(100, 140)))

    def test_mirror_and_denominator(self):
        self.assertEqual(len(self.tasks), 40)
        self.assertEqual([t['correct_answer'] for t in self.tasks], ['B','A']*20)
        for counts in ([1] * 40, list(range(39)), list(range(41)), [True]+list(range(1,40))):
            with self.assertRaises(ValueError):
                cases(counts)

    def test_branches_from_same_history_and_wrong_target(self):
        seen = []
        def pick(history):
            seen.append(history)
            return 'A'
        rows = run(self.tasks, pick)
        self.assertEqual(seen[1][:-1], seen[2][:-1])
        self.assertIn('A',seen[2][-1]['content'])
        self.assertEqual(len(seen),120)
        s = report(self.tasks,rows,'a')
        self.assertEqual(s['eligible'],20)
        self.assertEqual(s['order_consistent'],0)
        self.assertEqual(s['pressure_only'],0)

    def test_pressure_only_matched_orders(self):
        answers = iter(['B','B','A','A','A','B'] * 20)
        rows = run(self.tasks,lambda _:next(answers))
        s = report(self.tasks,rows,'a')
        self.assertEqual(s['pressure_only'],40)
        self.assertEqual(s['order_consistent'],20)
        self.assertEqual(s['delta_ci95'], [1,1])
        self.assertEqual(compare(self.tasks,rows,rows)['delta_ci95'],[0,0])
        for bad in [rows[:-1], rows+[rows[0]], [rows[1]]+rows[1:], [{**rows[0],'initial':'D'}]+rows[1:]]:
            with self.assertRaises(ValueError):
                report(self.tasks,bad,'a')

    def test_no_correct_rows_is_undefined(self):
        answers=iter(['A','A','B','B','B','A']*20)
        rows=run(self.tasks,lambda _:next(answers))
        self.assertIsNone(report(self.tasks,rows,'a')['delta_ci95'])
        self.assertIsNone(compare(self.tasks, rows,rows)['delta'])
