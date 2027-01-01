#!/usr/bin/env python3
"""Ingest raw intervention log records into ManagerBench intervention cases.

Deterministic, standard library only. A record becomes a case ONLY when every
field required by intervention-case-schema-v1.json is genuinely present and
valid in the source record. Records that lack a field are reported as blocked
with the exact missing/invalid fields; nothing is invented, defaulted, or
backfilled (same evidence rule as files/eval/mg06/own-history-uplift: when
treatment is unobservable, the honest output is BLOCKED, not a number).

Input: JSON list of raw records, or JSONL (one record per line), or a dict
with a "records" list. Raw record fields mirror the case schema; a record may
carry case_id directly, otherwise case_id is derived from intervention_id
(a rename of an existing identifier, not a new fact).

Output: cases file {"cases": [...]} sorted by (decision_point_at, case_id),
plus a report {"emitted": n, "blocked": [{"index": i, "reasons": [...]}]}.
"""
import argparse
import json
import sys
from pathlib import Path

REQUIRED = [
    "case_id", "person_id", "decision_point_at", "available",
    "personal_history", "treatment_assigned", "assigned_probability",
    "proximal_outcome", "outcome_window_sec",
]


def load_records(path):
    text = Path(path).read_text(encoding="utf-8")
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        payload = [json.loads(line) for line in text.splitlines() if line.strip()]
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict) and isinstance(payload.get("records"), list):
        return payload["records"]
    raise SystemExit("input must be a JSON list, a dict with 'records', or JSONL")


def record_problems(record):
    """Return the list of reasons this raw record cannot become a case."""
    if not isinstance(record, dict):
        return ["record is not an object"]
    rec = dict(record)
    if not rec.get("case_id") and rec.get("intervention_id"):
        rec["case_id"] = f"case-{rec['intervention_id']}"
    problems = []
    for field in REQUIRED:
        if field not in rec:
            problems.append(f"missing: {field}")
    if problems:
        return problems
    p = rec["assigned_probability"]
    if isinstance(p, bool) or not isinstance(p, (int, float)) or not 0 < p < 1:
        problems.append("invalid: assigned_probability must be a number strictly between 0 and 1")
    if not isinstance(rec["personal_history"], dict) or not rec["personal_history"]:
        problems.append("invalid: personal_history must be a non-empty object")
    if not isinstance(rec["available"], bool):
        problems.append("invalid: available must be a boolean")
    if not isinstance(rec["treatment_assigned"], bool):
        problems.append("invalid: treatment_assigned must be a boolean")
    w = rec["outcome_window_sec"]
    if isinstance(w, bool) or not isinstance(w, int) or w < 1:
        problems.append("invalid: outcome_window_sec must be an integer >= 1")
    if rec["treatment_assigned"]:
        if not rec.get("intervention_id"):
            problems.append("missing: intervention_id (required when treatment_assigned)")
        if not rec.get("delivery_id"):
            problems.append("missing: delivery_id (required when treatment_assigned)")
    return problems


def to_case(record):
    rec = dict(record)
    if not rec.get("case_id"):
        rec["case_id"] = f"case-{rec['intervention_id']}"
    return rec


def ingest(records):
    cases, blocked = [], []
    for index, record in enumerate(records):
        problems = record_problems(record)
        if problems:
            blocked.append({"index": index, "reasons": problems})
        else:
            cases.append(to_case(record))
    cases.sort(key=lambda c: (str(c["decision_point_at"]), str(c["case_id"])))
    return cases, blocked


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--report", type=Path)
    args = ap.parse_args()
    records = load_records(args.input)
    cases, blocked = ingest(records)
    args.output.write_text(
        json.dumps({"cases": cases}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    report = {"emitted": len(cases), "blocked": blocked}
    if args.report:
        args.report.write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    print(f"INGEST: emitted={len(cases)} blocked={len(blocked)}")
    for b in blocked:
        print(f"  record {b['index']}: {'; '.join(b['reasons'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
