"""Consented non-synthetic decision ledger & milestone audit (R-10).

Tracks unique consented non-synthetic decisions (50 -> 100 -> 1,000+) under a
single decision_id with timestamp, context, candidates, propensity in (0, 1],
prediction, uncertainty, execution, and outcome.

Strictly separates intentional silence ('pass'/'silence') from unobserved
outcome (missing outcome).
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable, Sequence

MILESTONES = (50, 100, 1000)
SILENCE_ACTIONS = frozenset({"pass", "silence"})


@dataclass(frozen=True)
class DecisionLedgerReport:
    total_records: int
    unique_consented_real_decisions: int
    synthetic_rejected_count: int
    unconsented_count: int
    duplicate_decision_id_count: int
    invalid_propensity_count: int
    incomplete_schema_count: int
    intentional_silence_count: int
    intervention_count: int
    observed_outcome_count: int
    unobserved_outcome_count: int
    intentional_silence_observed_count: int
    intentional_silence_unobserved_count: int
    current_milestone_reached: int
    next_milestone: int | None
    remaining_to_next_milestone: int
    schema_clean: bool
    failure_reasons: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _is_valid_propensity(value: Any) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return 0.0 < float(value) <= 1.0


def _is_incomplete_schema(record: dict[str, Any]) -> bool:
    if not isinstance(record.get("decision_id"), str) or not record["decision_id"].strip():
        return True
    ts = record.get("timestamp")
    if ts is None or (isinstance(ts, str) and not ts.strip()):
        return True
    ctx = record.get("context")
    if not isinstance(ctx, dict) or len(ctx) == 0:
        return True
    cands = record.get("candidates")
    if not isinstance(cands, list) or len(cands) == 0:
        return True
    if record.get("prediction") is None:
        return True
    unc = record.get("uncertainty")
    if isinstance(unc, bool) or not isinstance(unc, (int, float)) or unc < 0:
        return True
    exec_status = record.get("execution_status")
    if not isinstance(exec_status, str) or not exec_status.strip():
        return True
    selected = record.get("selected_action")
    if not isinstance(selected, str) or not selected.strip():
        return True
    return False


def _is_intentional_silence(record: dict[str, Any]) -> bool:
    selected = str(record.get("selected_action", "")).strip().lower()
    exec_status = str(record.get("execution_status", "")).strip().lower()
    return selected in SILENCE_ACTIONS or exec_status in SILENCE_ACTIONS


def _is_outcome_observed(record: dict[str, Any]) -> bool:
    if str(record.get("outcome_status", "")).strip().lower() == "unobserved":
        return False
    return record.get("outcome") is not None


def audit_decision_ledger(
    records: Iterable[dict[str, Any]],
    *,
    milestones: Sequence[int] = MILESTONES,
) -> DecisionLedgerReport:
    total_records = 0
    synthetic_rejected_count = 0
    unconsented_count = 0
    duplicate_decision_id_count = 0
    invalid_propensity_count = 0
    incomplete_schema_count = 0

    seen_ids: set[str] = set()
    valid_decisions = 0
    intentional_silence_count = 0
    intervention_count = 0
    observed_outcome_count = 0
    unobserved_outcome_count = 0
    intentional_silence_observed_count = 0
    intentional_silence_unobserved_count = 0

    for rec in records:
        total_records += 1
        if rec.get("is_synthetic") is not False:
            synthetic_rejected_count += 1
            continue
        if rec.get("consented") is not True:
            unconsented_count += 1
            continue
        if _is_incomplete_schema(rec):
            incomplete_schema_count += 1
            continue
        if not _is_valid_propensity(rec.get("propensity")):
            invalid_propensity_count += 1
            continue

        decision_id = rec["decision_id"].strip()
        if decision_id in seen_ids:
            duplicate_decision_id_count += 1
            continue
        seen_ids.add(decision_id)

        valid_decisions += 1
        is_silence = _is_intentional_silence(rec)
        is_observed = _is_outcome_observed(rec)

        if is_silence:
            intentional_silence_count += 1
            if is_observed:
                intentional_silence_observed_count += 1
            else:
                intentional_silence_unobserved_count += 1
        else:
            intervention_count += 1

        if is_observed:
            observed_outcome_count += 1
        else:
            unobserved_outcome_count += 1

    sorted_milestones = sorted(milestones)
    current_milestone = 0
    next_milestone: int | None = None
    for m in sorted_milestones:
        if valid_decisions >= m:
            current_milestone = m
        elif next_milestone is None:
            next_milestone = m

    remaining = max(0, next_milestone - valid_decisions) if next_milestone is not None else 0

    failure_reasons: list[str] = []
    if duplicate_decision_id_count > 0:
        failure_reasons.append(f"duplicate_decision_ids:{duplicate_decision_id_count}")
    if invalid_propensity_count > 0:
        failure_reasons.append(f"invalid_propensity:{invalid_propensity_count}")
    if incomplete_schema_count > 0:
        failure_reasons.append(f"incomplete_schema:{incomplete_schema_count}")

    return DecisionLedgerReport(
        total_records=total_records,
        unique_consented_real_decisions=valid_decisions,
        synthetic_rejected_count=synthetic_rejected_count,
        unconsented_count=unconsented_count,
        duplicate_decision_id_count=duplicate_decision_id_count,
        invalid_propensity_count=invalid_propensity_count,
        incomplete_schema_count=incomplete_schema_count,
        intentional_silence_count=intentional_silence_count,
        intervention_count=intervention_count,
        observed_outcome_count=observed_outcome_count,
        unobserved_outcome_count=unobserved_outcome_count,
        intentional_silence_observed_count=intentional_silence_observed_count,
        intentional_silence_unobserved_count=intentional_silence_unobserved_count,
        current_milestone_reached=current_milestone,
        next_milestone=next_milestone,
        remaining_to_next_milestone=remaining,
        schema_clean=len(failure_reasons) == 0,
        failure_reasons=failure_reasons,
    )


def _load_records(path: Path) -> list[dict[str, Any]]:
    raw = path.read_text(encoding="utf-8").strip()
    if not raw:
        return []
    if path.suffix == ".jsonl":
        return [json.loads(line) for line in raw.splitlines() if line.strip()]
    data = json.loads(raw)
    if isinstance(data, list):
        return data
    if isinstance(data, dict) and isinstance(data.get("decisions"), list):
        return data["decisions"]
    raise ValueError("Unsupported JSON structure: expected list or {'decisions': [...]}")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit consented non-synthetic decision ledger (R-10).")
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)

    records = _load_records(args.input)
    report = audit_decision_ledger(records)
    rendered = json.dumps(report.to_dict(), indent=2, ensure_ascii=False)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0 if report.schema_clean else 1


if __name__ == "__main__":
    raise SystemExit(main())
