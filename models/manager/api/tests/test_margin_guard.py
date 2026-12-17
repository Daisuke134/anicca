import unittest

from models.manager.api.margin_guard import (
    KeyQuota,
    ModelPricing,
    UsageEvent,
    evaluate_api_economics,
)


class MarginGuardTest(unittest.TestCase):
    def setUp(self) -> None:
        self.pricing = {
            "manager-v3": ModelPricing(
                cost_input_per_1m_usd=0.20,
                cost_output_per_1m_usd=0.60,
                bill_input_per_1m_usd=0.80,
                bill_output_per_1m_usd=2.40,
            ),
            "loss-leader": ModelPricing(
                cost_input_per_1m_usd=1.00,
                cost_output_per_1m_usd=2.00,
                bill_input_per_1m_usd=0.50,
                bill_output_per_1m_usd=1.00,
            ),
        }

    def test_computes_external_margin_and_excludes_internal_traffic(self) -> None:
        events = [
            UsageEvent("cust-1", "manager-v3", 1_000_000, 500_000, is_internal=False),
            UsageEvent("internal-qa", "manager-v3", 2_000_000, 1_000_000, is_internal=True),
        ]
        quotas = {"cust-1": KeyQuota(max_requests=100, max_cost_usd=5.0, min_margin_ratio=0.50)}
        report = evaluate_api_economics(events, self.pricing, quotas)
        self.assertTrue(report["passes"], report["blockers"])
        self.assertEqual(report["external_requests"], 1)
        self.assertEqual(report["internal_requests_excluded"], 1)
        self.assertAlmostEqual(report["external_cost_usd"], 0.50, places=4)
        self.assertAlmostEqual(report["external_revenue_usd"], 2.00, places=4)
        self.assertAlmostEqual(report["external_gross_margin_ratio"], 0.75, places=4)

    def test_blocks_unknown_model_negative_margin_and_quota_overrun(self) -> None:
        events = [
            UsageEvent("cust-2", "loss-leader", 1_000_000, 1_000_000, is_internal=False),
            UsageEvent("cust-2", "unregistered-model", 1000, 1000, is_internal=False),
        ]
        quotas = {"cust-2": KeyQuota(max_requests=0, max_cost_usd=1.0, min_margin_ratio=0.20)}
        report = evaluate_api_economics(events, self.pricing, quotas)
        self.assertFalse(report["passes"])
        joined = " ".join(report["blockers"])
        self.assertIn("unknown_model_pricing:unregistered-model", joined)
        self.assertIn("quota_requests_exceeded:cust-2", joined)
        self.assertIn("quota_cost_exceeded:cust-2", joined)
        self.assertIn("margin_below_floor:cust-2", joined)


if __name__ == "__main__":
    unittest.main()
