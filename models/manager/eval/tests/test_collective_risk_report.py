import unittest

from models.manager.eval import collective_risk as c
from models.manager.eval import collective_risk_report as report


class ReceiptTest(unittest.TestCase):
    def setUp(self):
        self.data = [([[4]*6 for _ in range(5)], [0]*6) for _ in range(12)]
        def receipt(value, adapter):
            forecasts = [[value]*6 for _ in range(12)]
            return dict(source=c.SHA256, base=c.BASE, adapter=adapter, runtime="0.3.38",
                        forecasts=forecasts, metrics=c.evaluate(self.data, forecasts, "test"))
        self.base, self.manager = receipt(0, None), receipt(2, c.ADAPTER)

    def test_cohort_and_direction(self):
        out = report.build(self.data, self.base, self.manager)
        self.assertEqual(out['manager_minus']['base']['delta'], 2)
        self.assertEqual(out['manager_minus']['equal']['delta'], 0)
        self.assertEqual(out['manager_minus']['repeat']['delta'], -2)
        self.assertEqual(out['scores']['repeat']['total_mae'], 24)
        self.assertNotIn('forecasts', str(out))

    def test_fail_closed(self):
        for key, value in [('source','x'), ('base','y'), ('runtime','z'), ('adapter',None),
                           ('metrics',{}), ('forecasts',[[0]*6]*12), ('forecasts',[])]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                report.build(self.data, self.base, dict(self.manager, **{key:value}))
        with self.assertRaises(ValueError):
            report.build(self.data, self.manager, self.base)
