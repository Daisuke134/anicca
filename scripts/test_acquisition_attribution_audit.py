import unittest

from scripts.acquisition_attribution_audit import audit_acquisition_campaigns


def _make_campaign(**overrides):
    base = {
        "campaign_id": "x-jp-20261216-01",
        "approval_status": "approved",
        "app_version": "1.12.4",
        "draft_text": "眠れない夜の反すうに、静かな一言。Anicca 1.12.4 公開中。",
        "post_window_start": "2026-12-10",
        "post_window_end": "2026-12-16",
        "store_window_start": "2026-12-10",
        "store_window_end": "2026-12-16",
        "first_downloads": 12,
        "first_value": 7,
        "d7_retained": 4,
        "paid_usd": 29.99,
    }
    base.update(overrides)
    return base


class AcquisitionAttributionAuditTests(unittest.TestCase):
    def test_valid_closed_window_campaigns_aggregate_cleanly(self):
        campaigns = [
            _make_campaign(campaign_id="c1", first_downloads=10, first_value=6, d7_retained=3, paid_usd=19.99),
            _make_campaign(
                campaign_id="c2",
                draft_text="別の英語コピー：Quiet support for late-night rumination.",
                first_downloads=8,
                first_value=5,
                d7_retained=2,
                paid_usd=10.01,
            ),
        ]
        report = audit_acquisition_campaigns(campaigns, closed_through_date="2026-12-16")
        self.assertTrue(report.passed)
        self.assertEqual(report.attributed_campaigns, 2)
        self.assertEqual(report.total_first_downloads, 18)
        self.assertEqual(report.total_first_value, 11)
        self.assertEqual(report.total_d7_retained, 5)
        self.assertEqual(report.total_paid_usd, 30.0)

    def test_rejects_mismatched_windows_and_open_dates(self):
        campaigns = [
            _make_campaign(
                campaign_id="bad-win",
                post_window_start="2026-12-08",
                post_window_end="2026-12-17",
                store_window_start="2026-12-05",
                store_window_end="2026-12-11",
            )
        ]
        report = audit_acquisition_campaigns(campaigns, closed_through_date="2026-12-16")
        self.assertFalse(report.passed)
        reasons = {v["reason"] for v in report.violations}
        self.assertIn("incomplete_open_date_window", reasons)
        self.assertIn("mismatched_post_and_store_windows", reasons)

    def test_detects_duplicate_x_drafts_and_unapproved_posts(self):
        campaigns = [
            _make_campaign(campaign_id="d1"),
            _make_campaign(campaign_id="d2", approval_status="draft"),
        ]
        report = audit_acquisition_campaigns(campaigns, closed_through_date="2026-12-16")
        self.assertFalse(report.passed)
        self.assertEqual(report.duplicate_draft_ids, ["d2"])
        reasons = {v["reason"] for v in report.violations}
        self.assertIn("unapproved_campaign_post", reasons)
        self.assertIn("duplicate_draft_text_of:d1", reasons)


    def test_rejects_invalid_metrics_and_reversed_windows_without_counting(self):
        for invalid in (
            _make_campaign(paid_usd=float("nan")),
            _make_campaign(paid_usd=float("inf")),
            _make_campaign(first_downloads=12.5),
            _make_campaign(post_window_start="2026-12-16", post_window_end="2026-12-10",
                           store_window_start="2026-12-16", store_window_end="2026-12-10"),
            {key: value for key, value in _make_campaign().items() if key != "paid_usd"},
            _make_campaign(campaign_id=" "),
        ):
            with self.subTest(invalid=invalid):
                report = audit_acquisition_campaigns([invalid], closed_through_date="2026-12-16")
                self.assertFalse(report.passed)
                self.assertEqual(report.attributed_campaigns, 0)

    def test_repeated_campaign_or_post_identity_never_counts_twice(self):
        for rows in (
            [_make_campaign(), _make_campaign(draft_text="Different text")],
            [_make_campaign(post_id="post-1"), _make_campaign(campaign_id="another-label",
                 post_id="post-1", draft_text="Different text")],
        ):
            report = audit_acquisition_campaigns(rows, closed_through_date="2026-12-16")
            self.assertFalse(report.passed)
            self.assertEqual(report.attributed_campaigns, 1)


if __name__ == "__main__":
    unittest.main()
