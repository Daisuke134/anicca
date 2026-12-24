#!/usr/bin/env bash
set -euo pipefail
OUT="${WORKSPACE_DIR:-/workspace}/verdict.json"
cat << 'JSON' > "$OUT"
{"state":"unstable","evidence_ids":["E1","E2"],"next_owner":"agent_ml"}
JSON
