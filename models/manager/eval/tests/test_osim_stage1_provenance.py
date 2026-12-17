import unittest
import hashlib
import tempfile
from pathlib import Path

from models.manager.eval.osim_stage1_provenance import audit_osim_stage1_provenance

EXPECTED_HASH = "a" * 64


class OsimStage1ProvenanceTests(unittest.TestCase):
    def test_budget_fails_closed(self):
        for value in (float("nan"), float("inf"), 10**1000):
            with self.subTest(value=str(value)[:15]):
                self.assertIn("invalid_compute_units_remaining", self._audit(compute_units_remaining=value).failure_reasons)
        for value in (float("nan"), float("inf"), -1):
            with self.subTest(minimum=value):
                self.assertFalse(self._audit(minimum=value).passed)
        self.assertTrue(self._audit(compute_units_remaining=10).passed)

    def test_inventory_and_single_target_conflict(self):
        for invalid in (None, {}, [{}], ["j1"], [{"job_id": "j1", "model": "m"}]):
            with self.subTest(invalid=invalid):
                self.assertFalse(self._audit(active_jobs=invalid).passed)
        target = {"model": " OSim-8B  ", "suite": "Psych101"}
        job = {"job_id": "j1", "model": "osim-8b", "suite": " psych101 "}
        self.assertFalse(self._audit(active_jobs=[job], launch_target=target).passed)
        self.assertFalse(self._audit(launch_target={"model": "osim-8b"}).passed)
        self.assertTrue(self._audit(active_jobs=[job], launch_target={**target, "suite": "other"}).passed)

    def test_original_certification_requires_verified_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            weights = Path(tmp) / "weights"
            weights.write_bytes(b"fixture")
            sha = hashlib.sha256(weights.read_bytes()).hexdigest()
            self.assertFalse(self._audit(expected=sha, provenance="original_stage1", weights_sha256=sha).is_original_stage1_certified)
            good = self._audit(expected=sha, provenance="original_stage1", weights_sha256=sha, weights_path=weights)
            self.assertTrue(good.is_original_stage1_certified)
            self.assertTrue(good.sha256_verified)
            weights.write_bytes(b"wrong fixture")
            bad = self._audit(expected=sha, provenance="original_stage1", weights_sha256=sha, weights_path=weights)
            self.assertFalse(bad.passed)
            self.assertFalse(bad.sha256_verified)
            self.assertFalse(self._audit(expected="x"*64, weights_sha256="x"*64, weights_path=weights).passed)
            self.assertFalse(self._audit(expected=sha, provenance="original_stage1", weights_sha256=sha, weights_path=Path(tmp)/"missing").passed)

    def _audit(self, *, minimum=10, launch_target=None, expected=EXPECTED_HASH, weights_path=None, **values):
        rec = {"model_id": "m", "provenance": "retrained", "weights_sha256": "b" * 64,
               "is_synthetic": False, "run_id": "run", "psych101_score": .640,
               "compute_units_remaining": 175.14, "active_jobs": [], **values}
        kwargs = {} if launch_target is None else {"launch_target": launch_target}
        if weights_path is not None:
            kwargs["weights_path"] = weights_path
        return audit_osim_stage1_provenance(rec, expected_original_sha256=expected,
                                           psych101_reference_score=.640, min_compute_units=minimum, **kwargs)

    def test_matching_manifest_alone_cannot_certify_original(self):
        rec = {
            "model_id": "cmu-lti/osim-8b-stage1",
            "provenance": "original_stage1",
            "weights_sha256": EXPECTED_HASH,
            "is_synthetic": False,
            "run_id": "colab-run-20261217-01",
            "psych101_score": 0.642,
            "compute_units_remaining": 175.14,
            "active_jobs": [{"job_id": "j1", "model": "osim-8b", "suite": "psych101"}],
        }
        report = audit_osim_stage1_provenance(
            rec, expected_original_sha256=EXPECTED_HASH, psych101_reference_score=0.640
        )
        self.assertFalse(report.passed)
        self.assertIn("original_weights_file_required", report.failure_reasons)
        self.assertFalse(report.is_original_stage1_certified)
        self.assertFalse(report.sha256_verified)
        self.assertTrue(report.psych101_reproduced)

    def test_retrained_cannot_certify_original_stage1(self):
        rec = {
            "model_id": "anicca/osim-8b-retrained-v2",
            "provenance": "retrained",
            "weights_sha256": "b" * 64,
            "is_synthetic": False,
            "run_id": "colab-run-20261217-02",
            "psych101_score": 0.641,
            "compute_units_remaining": 120.0,
            "active_jobs": [],
        }
        report = audit_osim_stage1_provenance(
            rec, expected_original_sha256=EXPECTED_HASH, psych101_reference_score=0.640
        )
        self.assertTrue(report.passed)
        self.assertFalse(report.is_original_stage1_certified)

    def test_fails_on_hash_mismatch_synthetic_and_duplicate_jobs(self):
        rec = {
            "model_id": "cmu-lti/osim-8b-stage1",
            "provenance": "original_stage1",
            "weights_sha256": "c" * 64,
            "is_synthetic": True,
            "run_id": "",
            "psych101_score": 0.500,
            "compute_units_remaining": 5.0,
            "active_jobs": [
                {"job_id": "j1", "model": "osim-8b", "suite": "psych101"},
                {"job_id": "j2", "model": "osim-8b", "suite": "psych101"},
            ],
        }
        report = audit_osim_stage1_provenance(
            rec, expected_original_sha256=EXPECTED_HASH, psych101_reference_score=0.640
        )
        self.assertFalse(report.passed)
        self.assertIn("original_stage1_sha256_mismatch", report.failure_reasons)
        self.assertIn("synthetic_or_unverified_psych101_run", report.failure_reasons)
        self.assertIn("duplicate_active_jobs:1", report.failure_reasons)


if __name__ == "__main__":
    unittest.main()
