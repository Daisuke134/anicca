"""Guard the pass/fail roadmap list (docs/superpowers/specs/roadmap-status.json).

Best practice (Anthropic, "Effective harnesses for long-running agents"): keep the
feature list in JSON, mark each item pass/fail, and only flip an item after it is
verified end to end. These tests keep the list in step with the spec's R-ids and
stop an item from being marked done without evidence.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
STATUS = ROOT / "docs/superpowers/specs/roadmap-status.json"
SPEC = ROOT / "docs/superpowers/specs/2026-12-10-anicca-7pillar-architecture-and-roadmap.md"
EVIDENCE_REF = re.compile(r"(#\d{3,}|run \d{6,}|runs/\d{6,})", re.IGNORECASE)


def _load():
    return json.loads(STATUS.read_text(encoding="utf-8"))


def test_every_spec_r_id_has_exactly_one_status_row():
    spec_ids = sorted(set(re.findall(r"\*\*(R-\d{2})", SPEC.read_text(encoding="utf-8"))))
    row_ids = [item["id"] for item in _load()["items"]]
    assert len(row_ids) == len(set(row_ids))
    assert sorted(row_ids) == spec_ids


def test_rows_have_the_fixed_shape():
    allowed = {"id", "priority", "title", "wave", "passes", "evidence", "gap", "needs"}
    for item in _load()["items"]:
        assert set(item) == allowed, item["id"]
        assert isinstance(item["passes"], bool)
        assert isinstance(item["evidence"], list)
        assert isinstance(item["needs"], list)


def test_passing_rows_cite_a_merged_pr_or_run_and_have_no_gap():
    for item in _load()["items"]:
        if item["passes"]:
            assert any(EVIDENCE_REF.search(e) for e in item["evidence"]), item["id"]
            assert item["gap"] == "", item["id"]
            assert item["needs"] == [], item["id"]


def test_failing_rows_say_what_is_missing():
    for item in _load()["items"]:
        if not item["passes"]:
            assert item["gap"].strip(), item["id"]


def test_priorities_are_unique_and_contiguous():
    priorities = sorted(item["priority"] for item in _load()["items"])
    assert priorities == list(range(1, len(priorities) + 1))


def test_withdrawn_browser_extension_is_not_a_delivery_target():
    items = {row["id"]: row["title"] for row in _load()["items"]}
    assert "R-13" not in items
    assert all("Anicca Aside" not in title for title in items.values())
    # Preserve references to later work when the priority list closes the gap.
    assert "YouTube" in items["R-14"]
    assert "R-20" in items
