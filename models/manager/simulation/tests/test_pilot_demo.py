import json
import unittest

from models.manager.simulation.pilot_demo import (
    CandidateVariant,
    SURFACE_CONFIG,
    main,
    simulate_pilot_variants,
)


class PilotDemoTest(unittest.TestCase):
    def test_outreach_prefers_concise_over_bloated_pitch(self):
        short_copy = (
            "Simulate 5,000 buyer reactions before launching your campaign. "
            "4-week paid pilot at $5,000/mo."
        )
        bloated_copy = "Long unfocused enterprise pitch text. " * 25
        report = simulate_pilot_variants(
            surface="outreach",
            variants=[
                CandidateVariant(variant_id="bloated", content=bloated_copy),
                CandidateVariant(variant_id="concise", content=short_copy),
            ],
        )
        self.assertTrue(report["is_synthetic"])
        self.assertEqual(report["winner_variant_id"], "concise")
        self.assertGreater(report["lift_vs_first_variant"], 0.0)
        for row in report["ranked_results"]:
            self.assertTrue(row["is_synthetic"])
            self.assertTrue(row["safety_ok"])
            self.assertTrue(row["latency_ok"])

    def test_all_five_surfaces_run_and_tag_synthetic(self):
        for surface in SURFACE_CONFIG:
            report = simulate_pilot_variants(
                surface=surface,
                variants=[
                    CandidateVariant(
                        variant_id="a",
                        content="One breath, drop the 3am loop right now.",
                        latency_ms=350.0,
                    ),
                    CandidateVariant(
                        variant_id="b",
                        content="3am brain arguing like an unpaid intern.",
                        latency_ms=420.0,
                    ),
                ],
            )
            self.assertEqual(report["surface"], surface)
            self.assertTrue(report["is_synthetic"])
            self.assertEqual(len(report["ranked_results"]), 2)

    def test_latency_gate_demotes_slow_live_variant(self):
        report = simulate_pilot_variants(
            surface="youtube_live",
            variants=[
                CandidateVariant(variant_id="slow", content="Late joke", latency_ms=3500.0),
                CandidateVariant(variant_id="fast", content="Snappy live joke", latency_ms=450.0),
            ],
        )
        self.assertEqual(report["winner_variant_id"], "fast")
        slow_row = [r for r in report["ranked_results"] if r["variant_id"] == "slow"][0]
        self.assertFalse(slow_row["latency_ok"])

    def test_invalid_surface_raises(self):
        with self.assertRaises(ValueError):
            simulate_pilot_variants(
                surface="unknown_surface",
                variants=[CandidateVariant(variant_id="v1", content="hello")],
            )


if __name__ == "__main__":
    unittest.main()
