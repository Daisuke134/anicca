import unittest

from scripts.outreach_pipeline_guard import audit_outreach_pipeline


def _make_entry(**overrides):
    base = {
        "organization": "humans&",
        "program": "research-partnership",
        "category": "outreach",
        "status": "awaiting_approval",
        "deadline": "2027-01-15",
        "already_applied": False,
        "owner": "Daisuke",
        "next_check_date": "2026-12-20",
        "explicit_approval": False,
        "contact_email": "keiodaisuke@gmail.com",
        "draft_text": "Contact me at keiodaisuke@gmail.com regarding ManagerBench collaboration.",
    }
    base.update(overrides)
    return base


class OutreachPipelineGuardTests(unittest.TestCase):
    def test_valid_pipeline_passes_and_lists_ready_for_approval(self):
        entries = [
            _make_entry(organization="humans&", status="awaiting_approval", explicit_approval=False),
            _make_entry(
                organization="YC",
                program="W27",
                status="submitted",
                already_applied=True,
                explicit_approval=True,
                deadline="2026-12-31",
            ),
            _make_entry(organization="SkyDeck", program="GPU-grant", status="not_started", deadline="rolling"),
        ]
        report = audit_outreach_pipeline(entries)
        self.assertTrue(report.passed)
        self.assertEqual(report.valid_entries, 3)
        self.assertEqual(report.ready_for_approval, ["humans& (research-partnership)"])

    def test_fail_closed_on_forbidden_phrases_and_wrong_email(self):
        entries = [
            _make_entry(
                organization="Simile",
                draft_text="Avoid the Physical AI Cemetery with $2,188 MRR. Reach wrong@anicca.ai",
                contact_email="founder@anicca.ai",
            )
        ]
        report = audit_outreach_pipeline(entries)
        self.assertFalse(report.passed)
        reasons = {v["reason"] for v in report.violations}
        self.assertIn("forbidden_phrase:physical_ai_cemetery", reasons)
        self.assertIn("forbidden_figure:2188", reasons)
        self.assertIn("invalid_contact_email:founder@anicca.ai", reasons)
        self.assertIn("unauthorized_email_in_text:wrong@anicca.ai", reasons)

    def test_detects_duplicates_and_missing_approval(self):
        entries = [
            _make_entry(organization="Gallup", program="eval", status="submitted", explicit_approval=False),
            _make_entry(organization="Gallup", program="eval", status="drafting", already_applied=True),
        ]
        report = audit_outreach_pipeline(entries)
        self.assertFalse(report.passed)
        reasons = {v["reason"] for v in report.violations}
        self.assertIn("missing_explicit_approval_for_submission", reasons)
        self.assertIn("duplicate_pipeline_entry", reasons)
        self.assertIn("duplicate_application_already_applied", reasons)


if __name__ == "__main__":
    unittest.main()
