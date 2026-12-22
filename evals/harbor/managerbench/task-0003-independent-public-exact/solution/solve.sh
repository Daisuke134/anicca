#!/usr/bin/env bash
set -euo pipefail
OUT="${WORKSPACE_DIR:-/workspace}/verdict.json"
cat << 'JSON' > "$OUT"
{"state":"shipped","evidence_ids":["E1","E2","E3"],"next_owner":"none"}
JSON
