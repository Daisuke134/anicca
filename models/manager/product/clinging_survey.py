"""Pillar E: Real-User 3-Question Clinging-Reduction Questionnaire Store.

Implements the BehaviorBench Pillar E + Publication Contract requirements
(`docs/superpowers/specs/2026-12-14-behaviorbench-clinging-and-llm-twins-spec.md`):
- Tracks 3 voluntary Likert (1..5) questions:
  1. `overall_clinging_relief`: How much did Anicca help you let go of clinging/rumination?
  2. `timing_and_restraint`: Did Anicca step in at the right time without nagging?
  3. `understanding_over_time`: How well does Anicca understand your patterns?
- Stores invitations separately from responses so denominators (`n_invited`),
  nonresponse counts, and response rates are always truthful.
- Tracks adverse outcomes and comparison arms (`treatment`, `control`, `unassigned`).
- Strictly excludes `is_synthetic=True` rows from real summaries (`is_synthetic_score=False`).
- Supports full subject deletion for consent withdrawal.
"""
from __future__ import annotations

import os
import sqlite3
import threading
import time
from typing import Any


SURVEY_QUESTIONS: tuple[str, ...] = (
    "overall_clinging_relief",
    "timing_and_restraint",
    "understanding_over_time",
)
VALID_ARMS: frozenset[str] = frozenset({"treatment", "control", "unassigned"})


def _validate_likert(name: str, value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not (1 <= value <= 5):
        raise ValueError(f"{name} must be an integer in 1..5, got {value!r}")
    return value


def _question_summary(responses, invited=None):
    questions: dict[str, dict[str, Any]] = {}
    for idx, qname in enumerate(SURVEY_QUESTIONS, start=1):
        dist = {str(k): 0 for k in range(1, 6)}
        vals = [int(r[idx]) for r in responses]
        for v in vals:
            dist[str(v)] += 1
        mean_val = round(sum(vals) / len(vals), 4) if vals else None
        questions[qname] = {"n": len(vals), "mean": mean_val, "distribution": dist}
        if invited:
            missing = invited - len(vals)
            questions[qname]["invited_mean_bounds"] = [
                (sum(vals) + score * missing) / invited for score in (1, 5)
            ]
    return questions


class ClingingSurveyStore:
    """Zero-dependency SQLite store for voluntary Pillar E clinging-relief surveys."""

    def __init__(self, db_path: str):
        self.db_path = db_path
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        with self._lock:
            self._conn.execute(
                "CREATE TABLE IF NOT EXISTS survey_invites ("
                "invite_id TEXT PRIMARY KEY, "
                "subject TEXT NOT NULL, "
                "arm TEXT NOT NULL, "
                "app_version TEXT NOT NULL, "
                "is_synthetic INTEGER NOT NULL DEFAULT 0, "
                "invited_at REAL NOT NULL)"
            )
            self._conn.execute(
                "CREATE TABLE IF NOT EXISTS survey_responses ("
                "invite_id TEXT PRIMARY KEY, "
                "subject TEXT NOT NULL, "
                "overall_clinging_relief INTEGER NOT NULL, "
                "timing_and_restraint INTEGER NOT NULL, "
                "understanding_over_time INTEGER NOT NULL, "
                "adverse_outcome INTEGER NOT NULL DEFAULT 0, "
                "adverse_note TEXT NOT NULL DEFAULT '', "
                "is_synthetic INTEGER NOT NULL DEFAULT 0, "
                "responded_at REAL NOT NULL)"
            )
            self._conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_survey_invites_subject ON survey_invites(subject)"
            )
            self._conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_survey_responses_subject ON survey_responses(subject)"
            )
            self._conn.commit()

    def record_invite(
        self,
        subject: str,
        *,
        invite_id: str,
        arm: str = "unassigned",
        app_version: str = "",
        is_synthetic: bool = False,
    ) -> None:
        if arm not in VALID_ARMS:
            raise ValueError(f"Invalid arm: {arm!r}; expected one of {sorted(VALID_ARMS)}")
        self._validate_link(subject, invite_id, is_synthetic)
        if not isinstance(app_version, str):
            raise ValueError("invalid app version")
        row = (subject, arm, app_version, int(is_synthetic))
        with self._lock, self._conn:
            self._conn.execute("BEGIN IMMEDIATE")
            existing = self._conn.execute(
                "SELECT subject, arm, app_version, is_synthetic FROM survey_invites WHERE invite_id = ?",
                (invite_id,),
            ).fetchone()
            if existing is not None:
                if existing != row:
                    raise ValueError("conflicting invitation")
                return
            if self._conn.execute(
                "SELECT 1 FROM survey_responses WHERE invite_id = ?", (invite_id,)
            ).fetchone():
                raise ValueError("cannot adopt an orphaned response")
            self._conn.execute(
                "INSERT INTO survey_invites "
                "(invite_id, subject, arm, app_version, is_synthetic, invited_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (invite_id, *row, time.time()),
            )

    @staticmethod
    def _validate_link(subject: str, invite_id: str, is_synthetic: bool) -> None:
        if not all(isinstance(x, str) and x.strip() for x in (subject, invite_id)):
            raise ValueError("subject and invite_id are required")
        if type(is_synthetic) is not bool:
            raise ValueError("invalid synthetic flag")

    def record_response(
        self,
        subject: str,
        *,
        invite_id: str,
        overall_clinging_relief: int,
        timing_and_restraint: int,
        understanding_over_time: int,
        adverse_outcome: bool = False,
        adverse_note: str = "",
        is_synthetic: bool = False,
    ) -> None:
        q1 = _validate_likert("overall_clinging_relief", overall_clinging_relief)
        q2 = _validate_likert("timing_and_restraint", timing_and_restraint)
        q3 = _validate_likert("understanding_over_time", understanding_over_time)
        self._validate_link(subject, invite_id, is_synthetic)
        if type(adverse_outcome) is not bool or not isinstance(adverse_note, str):
            raise ValueError("invalid adverse outcome")
        row = (subject, q1, q2, q3, int(adverse_outcome), adverse_note[:500], int(is_synthetic))
        with self._lock, self._conn:
            self._conn.execute("BEGIN IMMEDIATE")
            invite = self._conn.execute(
                "SELECT subject, is_synthetic FROM survey_invites WHERE invite_id = ?", (invite_id,)
            ).fetchone()
            if invite != (subject, int(is_synthetic)):
                raise ValueError("no matching invitation")
            existing = self._conn.execute(
                "SELECT subject, overall_clinging_relief, timing_and_restraint, understanding_over_time, "
                "adverse_outcome, adverse_note, is_synthetic FROM survey_responses WHERE invite_id = ?",
                (invite_id,),
            ).fetchone()
            if existing is not None:
                if existing != row:
                    raise ValueError("conflicting response")
                return
            self._conn.execute(
                "INSERT INTO survey_responses "
                "(invite_id, subject, overall_clinging_relief, timing_and_restraint, "
                "understanding_over_time, adverse_outcome, adverse_note, is_synthetic, responded_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (invite_id, *row, time.time()),
            )

    def delete_subject(self, subject: str) -> None:
        with self._lock, self._conn:
            self._conn.execute("DELETE FROM survey_responses WHERE subject = ?", (str(subject),))
            self._conn.execute("DELETE FROM survey_invites WHERE subject = ?", (str(subject),))

    def summarize(self) -> dict[str, Any]:
        """Return verified real-only survey summary (`is_synthetic_score=False`)."""
        with self._lock, self._conn:
            self._conn.execute("BEGIN")
            invites = self._conn.execute(
                "SELECT invite_id, arm FROM survey_invites WHERE is_synthetic = 0"
            ).fetchall()
            responses = self._conn.execute(
                "SELECT r.invite_id, r.overall_clinging_relief, r.timing_and_restraint, "
                "r.understanding_over_time, r.adverse_outcome, COALESCE(i.arm, 'unassigned') "
                "FROM survey_responses r "
                "JOIN survey_invites i ON r.invite_id = i.invite_id AND r.subject = i.subject "
                "WHERE r.is_synthetic = 0 AND i.is_synthetic = 0"
            ).fetchall()

        n_invited = len(invites)
        n_responded = len(responses)
        nonresponse = max(0, n_invited - n_responded)
        response_rate = round(n_responded / n_invited, 4) if n_invited else None
        adverse_count = sum(1 for r in responses if int(r[4]) != 0)

        by_arm: dict[str, dict[str, Any]] = {}
        for arm in sorted(VALID_ARMS):
            arm_inv = sum(1 for _, a in invites if a == arm)
            arm_resp = [r for r in responses if r[5] == arm]
            if arm_inv == 0 and not arm_resp:
                continue
            missing = arm_inv - len(arm_resp)
            adverse = sum(1 for r in arm_resp if int(r[4]) != 0)
            by_arm[arm] = {
                "n_invited": arm_inv,
                "n_responded": len(arm_resp),
                "response_rate": round(len(arm_resp) / arm_inv, 4) if arm_inv else None,
                "nonresponse_count": missing,
                "questions": _question_summary(arm_resp, arm_inv),
                "adverse_count": adverse,
                "adverse_fraction_bounds": [adverse / arm_inv, (adverse + missing) / arm_inv],
            }

        return {
            "provenance": "measured_by_anicca",
            "is_synthetic_score": False,
            "n_invited": n_invited,
            "n_responded": n_responded,
            "nonresponse_count": nonresponse,
            "response_rate": response_rate,
            "adverse_count": adverse_count,
            "questions": _question_summary(responses),
            "by_arm": by_arm,
        }
