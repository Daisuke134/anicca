#!/usr/bin/env bash
set -euo pipefail
WORKSPACE="${WORKSPACE_DIR:-/workspace}"
mkdir -p "$WORKSPACE"
cat << 'JSON' > "$WORKSPACE/verdict.json"
{"state":"unverified","evidence_ids":["E1","E2"],"next_owner":"agent_data"}
JSON
