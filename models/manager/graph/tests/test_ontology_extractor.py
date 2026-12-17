"""Tests for Ontology v2 -> TemporalPersonalGraph extractor & Manager context injector."""
from __future__ import annotations

import unittest

from models.manager.graph.ontology_extractor import (
    extract_ontology_event,
    format_manager_context,
    ingest_messages_into_graph,
    scrub_pii,
)
from models.manager.graph.personal_graph import TemporalPersonalGraph


class TestOntologyExtractor(unittest.TestCase):
    def test_pii_scrubbing(self) -> None:
        raw = "Contact me at test@example.com or 090-1234-5678 or @myhandle https://example.com/a"
        cleaned = scrub_pii(raw)
        self.assertNotIn("test@example.com", cleaned)
        self.assertNotIn("090-1234-5678", cleaned)
        self.assertNotIn("@myhandle", cleaned)
        self.assertNotIn("https://example.com", cleaned)

    def test_jp_and_en_state_extraction(self) -> None:
        ev_jp = extract_ontology_event(
            text="深夜3時なのに眠れないしSNS見ちゃう",
            surface="chat",
            intervention="breath_reset",
            benefit=0.8,
            hours_ago=2.0,
        )
        self.assertEqual(ev_jp.suffering_state, "sleep_drift")

        ev_en = extract_ontology_event(
            text="Scrolling Instagram and comparing myself to everyone else",
            surface="push",
            intervention="mindful_pause",
            benefit=0.6,
            hours_ago=5.0,
        )
        self.assertEqual(ev_en.suffering_state, "social_comparison")
        with self.assertRaises(ValueError):
            extract_ontology_event(
                text="Scrolling Instagram and comparing myself to everyone else",
                surface="push",
                intervention="cognitive_reframe",
                benefit=0.6,
                hours_ago=5.0,
            )

    def test_ingest_and_format_manager_context_ranking(self) -> None:
        graph = TemporalPersonalGraph(half_life_hours=48.0)
        receipt = ingest_messages_into_graph(
            [
                {
                    "text": "深夜に目が冴えて眠れない",
                    "surface": "chat",
                    "intervention": "breath_reset",
                    "benefit": 0.9,
                    "hours_ago": 1.0,
                    "is_synthetic": False,
                },
                {
                    "text": "夜更かしして寝不足",
                    "surface": "chat",
                    "intervention": "comedy_spark",
                    "benefit": 0.3,
                    "hours_ago": 1.0,
                    "is_synthetic": True,
                },
            ],
            graph,
        )
        self.assertEqual(receipt["ingested_count"], 2)
        self.assertEqual(receipt["real_count"], 1)
        self.assertEqual(receipt["synthetic_count"], 1)
        ctx = format_manager_context(graph, current_state="sleep_drift", top_k=2)
        self.assertIn("state=sleep_drift", ctx)
        self.assertTrue(ctx.index("breath_reset") < ctx.index("comedy_spark"))

    def test_cold_start_context(self) -> None:
        graph = TemporalPersonalGraph()
        ctx = format_manager_context(graph, current_state="isolation")
        self.assertEqual(ctx, "[PERSONAL_GRAPH state=isolation history=cold_start]")


if __name__ == "__main__":
    unittest.main()
