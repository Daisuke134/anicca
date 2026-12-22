"""Audit the complete offline export directory, including retained withdrawals."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1] / "benchmarks"))
from audit_blind_ballots import check_provenance, packet_sha256

PANELS = json.loads((ROOT / "panels.json").read_text(encoding="utf-8"))
FINGERPRINT = packet_sha256(PANELS)
QUESTIONS = {p["panel"]: [q["qid"] for q in p["items"]] for p in PANELS}
FIELDS = ("primary", "secondary")
CHOICES = ("A", "B", "tie", "skip", "missing")
KEYS = {"schema", "packet_sha256", "panel", "rater_id", "source_type", "stage", "consent", "ratings"}


def audit_directory(directory):
    if not directory.is_dir():
        raise ValueError("missing export directory")
    seen, withdrawn, finals = {}, set(), []
    for path in directory.glob("*.json"):
        row = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(row, dict) or set(row) != KEYS or row["schema"] != "comedy-blind-review-v2":
            raise ValueError("invalid export")
        rater, panel, stage = row["rater_id"], row["panel"], row["stage"]
        if (not isinstance(rater, str) or not re.fullmatch(
                r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}", rater)
                or type(panel) is not int or panel not in QUESTIONS):
            raise ValueError("invalid anonymous ID or panel")
        check_provenance(seen, rater, panel, row["source_type"], row["packet_sha256"], FINGERPRINT)
        ratings = row["ratings"]
        if not isinstance(ratings, list) or row["consent"] is not (stage != "withdrawn"):
            raise ValueError("invalid consent")
        if stage == "withdrawn" and not ratings:
            withdrawn.add(rater)
            continue
        ids = QUESTIONS[panel]
        if not ((stage == "partial" and 0 < len(ratings) < len(ids))
                or (stage == "final" and len(ratings) == len(ids))):
            raise ValueError("invalid stage or length")
        for item, qid in zip(ratings, ids):
            if (not isinstance(item, dict) or set(item) != {"qid", *FIELDS} or item["qid"] != qid
                    or any(item[f] not in CHOICES for f in FIELDS)):
                raise ValueError("invalid question or choice")
        if stage == "final":
            finals.append(row)

    counted, counts, sources = set(), {}, Counter()
    for row in finals:
        rater = row["rater_id"]
        if rater in withdrawn:
            continue
        if rater in counted:
            raise ValueError("duplicate final")
        counted.add(rater)
        sources[row["source_type"]] += 1
        if row["source_type"] == "synthetic":
            continue
        for item in row["ratings"]:
            pair = counts.setdefault(item["qid"], {f: dict.fromkeys(CHOICES, 0) for f in FIELDS})
            for f in FIELDS:
                pair[f][item[f]] += 1
    return dict(packet_sha256=FINGERPRINT, withdrawn=len(withdrawn), counts=counts,
                synthetic_finals=sources["synthetic"], human_declared_finals=sources["human_declared"],
                human_status="SELF_REPORTED_HUMAN_UNVERIFIED" if counts else "NOT_MEASURED",
                publish_enabled=False, auto_reply_enabled=False)


if __name__ == "__main__":
    try:
        directory, = sys.argv[1:]
        print(json.dumps(audit_directory(Path(directory)), sort_keys=True))
    except (OSError, TypeError, ValueError):
        sys.exit("Invalid review directory or ballot")
