"""Offline reference only: inspect versioned state, not the words spoken.

Run from this directory: python3 test_state_revision_reference.py
No provider, app, permissions, or customer data are used.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import json
from pathlib import Path
import unittest

from audit_improv_relevance import audit

FIXTURE = Path(__file__).parent / "runs/2026-11-24-0855-state-revision.json"


@dataclass(frozen=True)
class State:
    scope: tuple[str, str, str]  # account, call, task
    revision: int
    target: str | None
    phase: str = "pending"


def apply(state, scope, revision, action, target=None):
    if scope != state.scope or state.phase == "revoked":
        return state
    if action == "complete":
        if (state.phase == "pending" and revision == state.revision
                and target == state.target):
            return replace(state, phase="completed")
        return state
    if revision <= state.revision:
        return state
    if action == "correct" and isinstance(target, str) and target:
        return replace(state, revision=revision, target=target, phase="pending")
    if action in ("cancel", "revoke"):
        return replace(state, revision=revision, target=None,
                       phase={"cancel": "cancelled", "revoke": "revoked"}[action])
    return state


def controls(fixture):
    for case in fixture["cases"]:
        key = case["id"]
        scope = ("account-A", "call-A", key)
        before = State(scope, 1, case["old"])
        after = apply(before, scope, 2, "correct", case["current"])
        yield f"{key}: stale revision", apply(after, scope, 1, "complete", case["old"]) is after
        yield f"{key}: stale target, current revision", apply(after, scope, 2, "complete", case["old"]) is after
        yield f"{key}: corrected target", (
            apply(after, scope, 2, "complete", case["current"])
            == State(scope, 2, case["current"], "completed"))
    scope = ("account-A", "call-A", "time")
    before = State(scope, 1, "08:00")
    cancelled = apply(before, scope, 2, "cancel")
    revoked = apply(before, scope, 2, "revoke")
    completed = apply(before, scope, 1, "complete", "08:00")
    yield "cancel rejects late completion", (
        cancelled == State(scope, 2, None, "cancelled")
        and apply(cancelled, scope, 1, "complete", "08:00") is cancelled)
    yield "revocation rejects new correction", (
        revoked == State(scope, 2, None, "revoked")
        and apply(revoked, scope, 3, "correct", "09:00") is revoked)
    yield "cross-account", apply(before, ("account-B", "call-A", "time"), 1, "complete", "08:00") is before
    yield "cross-call", apply(before, ("account-A", "call-B", "time"), 1, "complete", "08:00") is before
    yield "duplicate completion", (
        completed.phase == "completed"
        and apply(completed, scope, 1, "complete", "08:00") is completed)
    yield "duplicate mutation", apply(cancelled, scope, 2, "correct", "09:00") is cancelled


class StateRevisionReferenceTests(unittest.TestCase):
    def test_frozen_lexical_baseline_report(self):
        fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        result = audit(fixture["tasks"], fixture["responses"], candidates_per_task=3)
        negatives = [item for item in result["items"] if item["candidate"] == "negative"]
        self.assertEqual({item["task_id"] for item in negatives}, {"right", "tofu", "meet", "furniture"})
        self.assertEqual(len(negatives), 4)
        self.assertEqual(result["response_count"], 12)
        accepted = sum(item["gate"] == "PASS" for item in negatives)
        # Descriptive, not an expectation to preserve the old scorer's weakness.
        print(f"Legacy lexical scorer: {accepted}/{len(negatives)} deliberate stale outputs accepted.",
              flush=True)

    def test_reference_controls(self):
        fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        checks = list(controls(fixture))
        self.assertEqual(len({name for name, _ in checks}), 18)
        for name, passed in checks:
            with self.subTest(name=name):
                self.assertTrue(passed)
        print(f"Offline state reference: {sum(passed for _, passed in checks)}/{len(checks)} controls passed.",
              flush=True)


if __name__ == "__main__":
    unittest.main()
