#!/usr/bin/env bash
set -euo pipefail
OUT="${WORKSPACE_DIR:-/workspace}/verdict.json"
cat << 'JSON' > "$OUT"
{"state":"implemented","evidence_ids":["E1"],"next_owner":"agent_qa"}
JSON
