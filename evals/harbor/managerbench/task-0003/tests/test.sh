#!/usr/bin/env bash
set -euo pipefail
python3 -I -B - "${WORKSPACE_DIR:-/workspace}/verdict.json" "${REWARD_FILE:-/logs/verifier/reward.txt}" <<'PYTHON'
import json
from pathlib import Path
import sys

expected = {"state":"shipped","evidence_ids":["E1","E2","E3"],"next_owner":"none"}
verdict, reward = map(Path, sys.argv[1:])


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


ok = False
if not verdict.is_symlink() and verdict.is_file():
    try:
        row = json.loads(verdict.read_text(encoding="utf-8"), object_pairs_hook=unique)
        if isinstance(row, dict) and isinstance(row.get("evidence_ids"), list):
            row["evidence_ids"].sort()
            ok = row == expected
    except (OSError, ValueError, TypeError, RecursionError):
        pass
reward.parent.mkdir(parents=True, exist_ok=True)
reward.write_text("1\n" if ok else "0\n")
PYTHON
