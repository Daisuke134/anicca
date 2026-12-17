import unittest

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

    def _audit(self, *, minimum=10, launch_target=None, **values):
        rec = {"model_id": "m", "provenance": "original_stage1", "weights_sha256": EXPECTED_HASH,
               "is_synthetic": False, "run_id": "run", "psych101_score": .640,
               "compute_units_remaining": 175.14, "active_jobs": [], **values}
        kwargs = {} if launch_target is None else {"launch_target": launch_target}
        return audit_osim_stage1_provenance(rec, expected_original_sha256=EXPECTED_HASH,
                                           psych101_reference_score=.640, min_compute_units=minimum, **kwargs)

    def test_original_stage1_certified_when_hash_and_psych101_match(self):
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
        self.assertTrue(report.passed)
        self.assertTrue(report.is_original_stage1_certified)
        self.assertTrue(report.sha256_verified)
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
