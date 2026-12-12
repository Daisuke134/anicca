"""TDD tests for the R-20 release-readiness gate (MOF manifest + model card + R-19 dependency)."""
import json
import tempfile
import unittest
from pathlib import Path

from models.manager.release.release_gate import (
    REPO_ROOT,
    evaluate_release_readiness,
    load_manifest,
    parse_model_card,
)


def _manifest(**overrides):
    m = {
        "mof_version": "1.0",
        "release": "manager-r20",
        "target_class": "III",
        "components": [
            {"name": "model_architecture", "category": "code", "path": "LICENSE", "license": "MIT"},
            {"name": "model_parameters_final", "category": "weights", "path": "LICENSE", "license": "MIT",
             "upstream": [{"name": "OSim-8B", "license": "MIT"}]},
            {"name": "technical_report", "category": "docs", "path": "LICENSE", "license": "CC-BY-4.0"},
            {"name": "evaluation_results", "category": "docs", "path": "LICENSE", "license": "CC-BY-4.0"},
            {"name": "model_card", "category": "docs", "path": "LICENSE", "license": "CC-BY-4.0"},
            {"name": "data_card", "category": "docs", "path": "LICENSE", "license": "CC-BY-4.0"},
        ],
    }
    m.update(overrides)
    return m


GOOD_CARD = """---
license: mit
pipeline_tag: text-generation
library_name: transformers
language: [en, ja]
base_model: cmu-lti/osim-8b
datasets: [LLM-Digital-Twin/Twin-2K-500]
---
# Manager
## Intended use
x
## Limitations
x
## Evaluation
x
"""


class ReleaseGateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.card = self.tmp / "card.md"
        self.card.write_text(GOOD_CARD)
        self.status = {"items": [{"id": "R-19", "passes": True}]}

    def test_ready_when_class_iii_complete_licensed_and_r19_passed(self):
        r = evaluate_release_readiness(_manifest(), model_card_path=self.card, roadmap_status=self.status)
        self.assertEqual(r["status"], "READY_FOR_OWNER_PUBLISH", r["blockers"])
        self.assertEqual(r["mof_class_met"], "III")

    def test_blocks_missing_required_component(self):
        m = _manifest()
        m["components"] = [c for c in m["components"] if c["name"] != "model_parameters_final"]
        r = evaluate_release_readiness(m, model_card_path=self.card, roadmap_status=self.status)
        self.assertIn("missing_component:model_parameters_final", r["blockers"])
        self.assertIsNone(r["mof_class_met"])

    def test_blocks_component_whose_file_does_not_exist(self):
        m = _manifest()
        m["components"][0]["path"] = "does/not/exist.py"
        r = evaluate_release_readiness(m, model_card_path=self.card, roadmap_status=self.status)
        self.assertIn("component_path_missing:model_architecture:does/not/exist.py", r["blockers"])

    def test_blocks_license_not_acceptable_for_category(self):
        m = _manifest()
        m["components"][0]["license"] = "CC-BY-NC-4.0"  # code must be OSI-approved
        r = evaluate_release_readiness(m, model_card_path=self.card, roadmap_status=self.status)
        self.assertIn("license_not_acceptable:model_architecture:code:CC-BY-NC-4.0", r["blockers"])

    def test_blocks_non_permissive_upstream_for_mit_weights(self):
        m = _manifest()
        m["components"][1]["upstream"] = [{"name": "Llama-3.1-Centaur-70B", "license": "LLAMA3_1_COMMUNITY_LICENSE"}]
        r = evaluate_release_readiness(m, model_card_path=self.card, roadmap_status=self.status)
        self.assertIn(
            "upstream_license_incompatible:model_parameters_final:Llama-3.1-Centaur-70B:LLAMA3_1_COMMUNITY_LICENSE",
            r["blockers"],
        )

    def test_blocks_model_card_missing_metadata_and_sections(self):
        self.card.write_text("---\nlicense: mit\n---\n# Manager\n")
        r = evaluate_release_readiness(_manifest(), model_card_path=self.card, roadmap_status=self.status)
        for key in ("pipeline_tag", "library_name", "language", "base_model", "datasets"):
            self.assertIn(f"model_card_missing_metadata:{key}", r["blockers"])
        self.assertIn("model_card_missing_section:limitations", r["blockers"])

    def test_blocks_card_license_mismatch_with_weights(self):
        self.card.write_text(GOOD_CARD.replace("license: mit", "license: apache-2.0"))
        r = evaluate_release_readiness(_manifest(), model_card_path=self.card, roadmap_status=self.status)
        self.assertIn("model_card_license_mismatch:apache-2.0!=MIT", r["blockers"])

    def test_blocks_until_r19_passes(self):
        r = evaluate_release_readiness(
            _manifest(), model_card_path=self.card, roadmap_status={"items": [{"id": "R-19", "passes": False}]}
        )
        self.assertIn("dependency_not_passed:R-19", r["blockers"])

    def test_blocks_pickle_weights(self):
        m = _manifest()
        m["components"][1]["format"] = "pytorch_bin"
        r = evaluate_release_readiness(m, model_card_path=self.card, roadmap_status=self.status)
        self.assertIn("weights_not_safetensors:model_parameters_final:pytorch_bin", r["blockers"])

    def test_parse_model_card_reads_lists(self):
        meta, sections = parse_model_card(GOOD_CARD)
        self.assertEqual(meta["language"], ["en", "ja"])
        self.assertIn("intended use", sections)

    def test_real_repo_manifest_reports_current_blockers_honestly(self):
        manifest = load_manifest()
        status = json.loads((REPO_ROOT / "docs/superpowers/specs/roadmap-status.json").read_text())
        r = evaluate_release_readiness(manifest, roadmap_status=status)
        # Weights do not exist yet (R-12 needs GPU) and R-19 has not passed, so the real release must be blocked.
        self.assertEqual(r["status"], "BLOCKED")
        self.assertIn("dependency_not_passed:R-19", r["blockers"])
        # Every declared upstream license on the real manifest must be compatible.
        self.assertFalse([b for b in r["blockers"] if b.startswith("upstream_license_incompatible")], r["blockers"])


if __name__ == "__main__":
    unittest.main()
