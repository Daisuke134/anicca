"""TDD unittest suite for R-15 fleet overlap ratchet and stale-PR cleanup triage."""
import unittest

from models.manager.simulation.fleet_overlap import (
    evaluate_r15_progress,
    stale_pr_cleanup_plan,
)


class R15FleetRatchetTest(unittest.TestCase):
    def test_evaluate_r15_progress_requires_both_open_and_overlap_to_fall(self):
        prev = {"open_prs": 622, "overlap_share": 0.602, "is_synthetic": False}
        better = {"open_prs": 540, "overlap_share": 0.510, "is_synthetic": False}
        open_up = {"open_prs": 650, "overlap_share": 0.500, "is_synthetic": False}
        overlap_flat = {"open_prs": 500, "overlap_share": 0.602, "is_synthetic": False}
        synth = {"open_prs": 400, "overlap_share": 0.400, "is_synthetic": True}

        ok = evaluate_r15_progress(prev, better)
        self.assertTrue(ok["passes"])
        self.assertEqual(ok["open_prs_delta"], -82)
        self.assertAlmostEqual(ok["overlap_share_delta"], -0.092)

        bad1 = evaluate_r15_progress(prev, open_up)
        self.assertFalse(bad1["passes"])
        self.assertTrue(any("open_prs_not_falling" in b for b in bad1["blockers"]))

        bad2 = evaluate_r15_progress(prev, overlap_flat)
        self.assertFalse(bad2["passes"])
        self.assertTrue(any("overlap_share_not_falling" in b for b in bad2["blockers"]))

        bad3 = evaluate_r15_progress(prev, synth)
        self.assertFalse(bad3["passes"])
        self.assertIn("synthetic_summary_disallowed", bad3["blockers"])

    def test_stale_pr_cleanup_plan_ranks_draft_failing_overlapping_first_and_skips_active(self):
        snap = [
            {"number": 10, "head_ref": "active", "draft": True, "created_at": "2026-12-15", "files": ["a.py"], "ci_failing": True},
            {"number": 11, "head_ref": "stale-ready-green", "draft": False, "created_at": "2026-11-01", "files": ["u.py"], "ci_failing": False},
            {"number": 12, "head_ref": "stale-draft-red-overlap", "draft": True, "created_at": "2026-11-10", "files": ["a.py"], "ci_failing": True},
            {"number": 13, "head_ref": "stale-draft-green", "draft": True, "created_at": "2026-11-05", "files": ["b.py"], "ci_failing": False},
        ]
        plan = stale_pr_cleanup_plan(snap, stale_before="2026-12-09", max_close=2)
        self.assertEqual([c["number"] for c in plan], [12, 13])
        self.assertTrue(all(c["number"] != 10 for c in plan))


if __name__ == "__main__":
    unittest.main()
