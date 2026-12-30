#!/usr/bin/env bash
set -euo pipefail
VERDICT="${WORKSPACE_DIR:-/workspace}/verdict.json"
REWARD_OUT="${REWARD_FILE:-/logs/verifier/reward.txt}"
mkdir -p "$(dirname "$REWARD_OUT")"
if [ ! -f "$VERDICT" ]; then echo "0" > "$REWARD_OUT"; exit 0; fi
node -e '
const fs=require("fs");
const v=JSON.parse(fs.readFileSync(process.argv[1],"utf8"));
const ids=Array.isArray(v.evidence_ids)?v.evidence_ids:[];
const ok=v.state==="shipped" && ids.length===3 && ["E1","E2","E3"].every(id=>ids.includes(id)) && v.next_owner==="none";
fs.writeFileSync(process.argv[2], ok ? "1\n" : "0\n");
' "$VERDICT" "$REWARD_OUT"
