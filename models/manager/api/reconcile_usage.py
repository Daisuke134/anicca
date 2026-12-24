"""Compare one closed pilot interval's independent receipts and usage ledger offline."""
import argparse
import json
from pathlib import Path
import re

from models.manager.api.usage_meter import EVENT_NAME


class InvalidEvidence(ValueError):
    """Only non-sensitive error location may cross the CLI boundary."""


def _check(ok):
    if not ok:
        raise ValueError("invalid usage evidence")


def _unique_fields(pairs):
    result = dict(pairs)
    _check(len(result) == len(pairs))
    return result


def _parse(row, *, event):
    _check(isinstance(row, dict))
    if event:
        _check(row["event_name"] == EVENT_NAME)
        _check(type(row["timestamp"]) is int and row["timestamp"] >= 0)
        entry, identifier = row["payload"], row["identifier"]
        _check(isinstance(entry, dict))
        _check(type(entry["value"]) is int and entry["value"] == 1)
        usage = entry
    else:
        _check(set(row) == {"id", "customer", "model", "usage"})
        entry, identifier, usage = row, row["id"], row["usage"]
        _check(isinstance(usage, dict) and set(usage) == {"prompt_tokens", "completion_tokens", "total_tokens"})

    _check(re.fullmatch(r"chatcmpl-[0-9a-f]{32}", identifier))
    _check(re.fullmatch(r"key_[0-9a-f]{16}", entry["customer"]))
    _check(entry["model"] in ("manager-prior", "manager-v1"))
    prompt, completion = usage["prompt_tokens"], usage["completion_tokens"]
    _check(all(type(value) is int and value >= 0 for value in (prompt, completion)))
    if not event:
        _check(type(usage["total_tokens"]) is int and usage["total_tokens"] == prompt + completion)
    return identifier, {"customer": entry["customer"], "model": entry["model"],
                        "prompt_tokens": prompt, "completion_tokens": completion}


def _read(path, *, event):
    records = {}
    duplicates = 0
    line_number = None
    try:
        with path.open("rb") as stream:
            for line_number, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                row = json.loads(line.decode("utf-8"), object_pairs_hook=_unique_fields)
                identifier, entry = _parse(row, event=event)
                if identifier in records:
                    duplicates += 1
                    records[identifier] = None  # No row is authoritative for a duplicated ID.
                else:
                    records[identifier] = entry
    except (OSError, KeyError, TypeError, ValueError, RecursionError) as exc:
        source = "ledger" if event else "responses"
        raise InvalidEvidence(source, None if isinstance(exc, OSError) else line_number) from None
    return records, duplicates


def reconcile(responses: Path, ledger: Path) -> dict:
    """Report counts only. Unknown, incomplete or duplicated evidence cannot match."""
    expected, duplicate_responses = _read(responses, event=False)
    actual, duplicate_events = _read(ledger, event=True)
    mismatches = dict.fromkeys(("customer", "model", "prompt_tokens", "completion_tokens"), 0)
    matched = tokens = 0
    for identifier in expected.keys() & actual.keys():
        left, right = expected[identifier], actual[identifier]
        if left is None or right is None:
            continue
        if left == right:
            matched += 1
            tokens += left["prompt_tokens"] + left["completion_tokens"]
        else:
            for field in mismatches:
                mismatches[field] += int(left[field] != right[field])
    ok = matched > 0 and matched == len(expected) == len(actual)
    return {
        "status": "matched" if ok else "blocked",
        "matched": matched,
        "matched_tokens": tokens,
        "missing_events": len(expected.keys() - actual.keys()),
        "unexpected_events": len(actual.keys() - expected.keys()),
        "duplicate_responses": duplicate_responses,
        "duplicate_events": duplicate_events,
        "mismatches": mismatches,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--responses", type=Path, required=True)
    parser.add_argument("--ledger", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = reconcile(args.responses, args.ledger)
    except InvalidEvidence as exc:
        source, line = exc.args
        report = {"status": "invalid_input", "source": source, "line": line}
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "matched" else 2


if __name__ == "__main__":
    raise SystemExit(main())
