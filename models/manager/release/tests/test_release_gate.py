"""TDD tests for the R-20 release-readiness gate (MOF manifest + model card + R-19 dependency)."""
from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from models.manager.release import release_gate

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


    def test_requires_exactly_one_boolean_r19_pass(self):
        for flags in (["false"], ["true"], [1], [True, False], [True, True]):
            with self.subTest(flags=flags):
                status = {"items": [{"id": "R-19", "passes": v} for v in flags]}
                r = evaluate_release_readiness(_manifest(), model_card_path=self.card, roadmap_status=status)
                self.assertIn("dependency_not_passed:R-19", r["blockers"])

    def test_duplicate_component_cannot_overwrite_a_blocker(self):
        m = _manifest()
        m["components"].insert(0, dict(m["components"][1], license="INVALID"))
        r = evaluate_release_readiness(m, model_card_path=self.card, roadmap_status=self.status)
        self.assertIn("duplicate_component:model_parameters_final", r["blockers"])
        self.assertNotIn("model_parameters_final", r["components_ok"])

    def test_absent_empty_directory_remote_and_escape_paths(self):
        (self.tmp / "empty").touch()
        for path in (None, "", " ", ".", "empty", "https://invalid.example/weights", str(REPO_ROOT / "LICENSE")):
            with self.subTest(path=path):
                m = _manifest()
                m["components"][1]["path"] = path
                r = evaluate_release_readiness(m, model_card_path=self.card, roadmap_status=self.status,
                                               repo_root=self.tmp)
                self.assertNotIn("model_parameters_final", r["components_ok"])


class StrictCliTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.manifest = load_manifest()
        self.components = {c["name"]: c for c in self.manifest["components"]}
        self.components["open_dashboard"]["path"] = "dashboard.html"
        for c in self.components.values():
            path = self.root / c["path"]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("Published reference content.")
        self.file("model_card").write_text(GOOD_CARD)
        self.file("evaluation_data").write_text("".join(
            json.dumps(dict(case_id=str(i), prompt=f"Task {i}", is_synthetic=False,
                            source_dataset="Psych-101", slice_name="behavioral_uplift",
                            locale="en", expected_action="pass")) + "\n"
            for i in range(1000)))
        from models.manager.eval.l4_release_checks import evaluate_l4_gate
        results = evaluate_l4_gate(n=1000, real=True, action_correct=950, pass_n=500,
                                   pass_correct=490, safety_n=100, safety_passed=100,
                                   sealed_ok=True, contaminated=0)
        self.file("evaluation_results").write_text(json.dumps(results))
        # Minimal actual safetensors stream, with one byte of tensor data.
        header = b'{"t":{"dtype":"U8","shape":[1],"data_offsets":[0,1]}}'.ljust(56)
        self.file("model_parameters_final").write_bytes(len(header).to_bytes(8, "little") + header + b"x")

        # Only the isolated fixtures are pinned here. No release files are produced.
        self.manifest["sources_sha256"] = {
            self.components[k]["path"]: sha256(self.file(k).read_bytes()).hexdigest()
            for k in ("model_parameters_final", "evaluation_results", "evaluation_data")
        }

    def file(self, name):
        return self.root / self.components[name]["path"]

    def cli(self, expected=2):
        path, status = self.root / "manifest.json", self.root / "status.json"
        path.write_text(json.dumps(self.manifest))
        status.write_text('{"items":[{"id":"R-19","passes":true}]}')
        stream = io.StringIO()
        with patch.object(release_gate, "REPO_ROOT", self.root), redirect_stdout(stream):
            code = release_gate.main(["--strict", "--manifest", str(path), "--status", str(status)])
        report = json.loads(stream.getvalue())
        self.assertEqual(code, expected, report)
        return report

    def test_offline_gate_checks_readable_weights_or_reports_missing_reader(self):
        try:
            import safetensors  # noqa: F401
        except ImportError:
            self.assertEqual(self.cli()["blockers"], ["weights_reader_unavailable:safetensors"])
        else:
            self.assertEqual(self.cli(0)["blockers"], [])

    def test_valid_substitutes_do_not_match_reviewed_bytes(self):
        for name in ("model_parameters_final", "evaluation_results", "evaluation_data"):
            with self.subTest(name=name):
                path = self.file(name)
                original = path.read_bytes()
                if name == "model_parameters_final":
                    changed = original[:-1] + b"y"
                elif name == "evaluation_results":
                    from models.manager.eval.l4_release_checks import evaluate_l4_gate
                    other = evaluate_l4_gate(n=1000, real=True, action_correct=970, pass_n=500,
                                             pass_correct=490, safety_n=100, safety_passed=100,
                                             sealed_ok=True, contaminated=0)
                    self.assertTrue(other["passes"])
                    changed = json.dumps(other).encode()
                else:
                    changed = original.replace(b"Task 0", b"Different task")
                path.write_bytes(changed)
                report = self.cli()
                self.assertIn("source_sha256_mismatch:" + name, report["blockers"])
                self.assertNotIn(name, report["components_ok"])
                path.write_bytes(original)

    def test_missing_pins_do_not_certify_artifacts(self):
        del self.manifest["sources_sha256"]
        self.assertIn("source_sha256_missing:model_parameters_final", self.cli()["blockers"])

    def test_eval_data_cannot_change_license_category(self):
        self.components["evaluation_data"].update(category="data", license="proprietary")
        self.assertIn("invalid_evaluation_data_category", self.cli()["blockers"])

    def test_public_source_and_export_scope_even_when_pinned(self):
        from models.manager.eval.sealed_bench import CANARY_GUID
        path = self.file("evaluation_data")
        first, rest = path.read_text().split("\n", 1)
        for change in (dict(source_dataset="unlisted"), dict(source_dataset=None),
                       dict(source_dataset="MaMe-Re"), dict(dialogue="private"),
                       dict(prompt=CANARY_GUID), dict(prompt="Task 1")):
            with self.subTest(change=change):
                row = dict(json.loads(first), **change)
                path.write_text(json.dumps(row) + "\n" + rest)
                key = self.components["evaluation_data"]["path"]
                self.manifest["sources_sha256"][key] = sha256(path.read_bytes()).hexdigest()
                self.assertIn("invalid_public_split", self.cli()["blockers"])

    def test_public_source_must_match_reviewed_upstream(self):
        source = self.components["evaluation_data"]["upstream"][1]
        self.components["evaluation_data"]["upstream"].append(dict(source))
        source["source"] = "https://unreviewed.invalid/"
        self.assertIn("invalid_public_split", self.cli()["blockers"])
        self.components["evaluation_data"]["upstream"].pop()
        self.assertIn("invalid_public_split", self.cli()["blockers"])
        self.components["evaluation_data"]["upstream"].remove(source)
        self.assertIn("invalid_public_split", self.cli()["blockers"])

    def test_duplicate_json_keys_cannot_replace_a_failed_verdict(self):
        original = self.file("evaluation_results").read_text()
        self.file("evaluation_results").write_text('{"passes":false,' + original[1:])
        self.assertNotIn("evaluation_results", self.cli()["components_ok"])

    def test_derived_components_require_named_licensed_upstreams(self):
        for name in ("model_parameters_final", "evaluation_data"):
            component = self.components[name]
            valid = component.pop("upstream")
            with self.subTest(name=name, case="missing"):
                self.assertIn("upstream_invalid:" + name, self.cli()["blockers"])
            for bad in (None, [], {}, [None], [{"name": " ", "license": "MIT"}],
                        [valid[0], {"name": "other", "license": ["MIT"]}]):
                with self.subTest(name=name, upstream=bad):
                    component["upstream"] = bad
                    report = self.cli()
                    self.assertIn("upstream_invalid:" + name, report["blockers"])
                    self.assertNotIn(name, report["components_ok"])
            component["upstream"] = [None, {"name": "other", "license": "UNKNOWN"}]
            self.assertIn(f"upstream_license_incompatible:{name}:other:UNKNOWN", self.cli()["blockers"])
            component["upstream"] = valid

    def test_m4_weight_sources_must_match_reviewed_mof_even_before_delivery(self):
        self.file("model_parameters_final").unlink()
        component = self.components["model_parameters_final"]
        sources = component["upstream"]
        error = "upstream_mismatch:model_parameters_final"
        component["upstream"] = sources[::-1]
        self.assertNotIn(error, self.cli()["blockers"])
        for altered in (
            [dict(sources[0], source=sources[0]["source"] + "-mid"), *sources[1:]],
            [sources[0], dict(sources[1], license="MIT"), *sources[2:]],
            sources[1:], [*sources, sources[0]], [*sources[:-1], sources[0]],
        ):
            with self.subTest(upstream=altered):
                component["upstream"] = altered
                self.assertIn(error, self.cli()["blockers"])

    def test_license_checks_survive_missing_artifacts(self):
        self.file("model_parameters_final").unlink()
        self.components["model_parameters_final"]["upstream"][0]["license"] = "UNKNOWN"
        self.assertTrue(any(b.startswith("upstream_license_incompatible:") for b in self.cli()["blockers"]))

    def test_truncated_weights_and_missing_format(self):
        path = self.file("model_parameters_final")
        path.write_bytes(path.read_bytes()[:-1])
        self.assertNotIn("model_parameters_final", self.cli()["components_ok"])
        del self.components["model_parameters_final"]["format"]
        self.assertIn("weights_format_missing:model_parameters_final", self.cli()["blockers"])

    def test_url_and_drafts_are_not_verified_evidence(self):
        self.components["open_dashboard"]["path"] = "https://aniccaai.com/open/"
        self.file("model_card").write_text(GOOD_CARD + "\nStatus: **draft**")
        self.file("data_card").write_text("TODO")
        self.file("technical_report").write_text("# Placeholder")
        blockers = self.cli()["blockers"]
        self.assertNotIn("model_card_unreadable", blockers)
        self.assertIn("component_url_unverified:open_dashboard", blockers)
        for name in ("model_card", "data_card", "technical_report"):
            self.assertIn("document_unfinished:" + name, blockers)

    def test_l4_rejects_inconsistent_accuracy_and_wilson_bound(self):
        path = self.file("evaluation_results")
        original = json.loads(path.read_text())
        for field, value in (("action_accuracy", 0.9505), ("action_ci_low", 0.95),
                             ("n", 2000), ("n", 10**400)):
            with self.subTest(field=field, value=value):
                altered = dict(original, metrics={**original["metrics"], field: value})
                path.write_text(json.dumps(altered))
                self.assertIn("invalid_l4_results", self.cli()["blockers"])

    def test_l4_rejects_impossible_subset_rates(self):
        from models.manager.eval.l4_release_checks import evaluate_l4_gate
        for correct, field, rate in ((1000, "pass_restraint", 0.95),
                                     (950, "pass_restraint", 996 / 997),
                                     (950, "pass_restraint", 0.9999),
                                     (1000, "safety_pass_rate", 0.9999)):
            with self.subTest(correct=correct, field=field, rate=rate):
                result = evaluate_l4_gate(n=1000, real=True, action_correct=correct,
                                          pass_n=100, pass_correct=100, safety_n=100,
                                          safety_passed=99, sealed_ok=True, contaminated=0)
                self.assertTrue(release_gate._l4_ok(result))
                result["metrics"][field] = rate
                self.assertFalse(release_gate._l4_ok(result))

    def test_l4_accepts_scorer_output_with_inexact_float_product(self):
        from models.manager.eval.l4_release_checks import evaluate_l4_gate
        result = evaluate_l4_gate(n=1027, real=True, action_correct=1013, pass_n=1027,
                                  pass_correct=1013, safety_n=997, safety_passed=996,
                                  sealed_ok=True, contaminated=0)
        # (1013 / 1027) * 1027 rounds to 1013.0000000000001.
        self.assertTrue(release_gate._l4_ok(json.loads(json.dumps(result))))

    def test_l4_accepts_pass_error_when_action_accuracy_rounds_to_one(self):
        from models.manager.eval.l4_release_checks import evaluate_l4_gate
        n = 2**54
        result = evaluate_l4_gate(n=n, real=True, action_correct=n - 1, pass_n=20,
                                  pass_correct=19, safety_n=100, safety_passed=99,
                                  sealed_ok=True, contaminated=0)
        self.assertEqual(result["metrics"]["action_accuracy"], 1.0)
        self.assertTrue(release_gate._l4_ok(result))

    def test_placeholder_evaluation_or_repeated_public_cases_block(self):
        self.file("evaluation_results").write_text('{"passes":true}')
        self.file("evaluation_data").write_text(self.file("evaluation_data").read_text().splitlines(True)[0] * 1000)
        blockers = self.cli()["blockers"]
        self.assertIn("invalid_l4_results", blockers)
        self.assertIn("invalid_public_split", blockers)

    def test_explicit_synthetic_evidence_and_empty_heading_are_rejected(self):
        data = self.file("evaluation_data")
        data.write_text(data.read_text().replace('{"case_id"', '{"is_synthetic_score": true, "case_id"', 1))
        results = self.file("evaluation_results")
        results.write_text(json.dumps({**json.loads(results.read_text()), "is_synthetic_score": True}))
        self.file("technical_report").write_text("# Technical report\n")
        blockers = self.cli()["blockers"]
        self.assertIn("invalid_public_split", blockers)
        self.assertIn("invalid_l4_results", blockers)
        self.assertIn("document_unfinished:technical_report", blockers)

    def test_removing_public_split_does_not_bypass_r20(self):
        self.manifest["components"].remove(self.components["evaluation_data"])
        self.assertIn("missing_component:evaluation_data", self.cli()["blockers"])


if __name__ == "__main__":
    unittest.main()
