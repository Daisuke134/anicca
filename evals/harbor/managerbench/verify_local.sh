#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
PASS=0
TOTAL=0
for task in "$ROOT"/task-*; do
  TOTAL=$((TOTAL+1))
  TMP="$(mktemp -d)"
  cp "$task/environment/artifacts.json" "$TMP/artifacts.json"
  # 1. nop check (must score 0)
  WORKSPACE_DIR="$TMP" REWARD_FILE="$TMP/nop_reward.txt" bash "$task/tests/test.sh"
  NOP="$(tr -d '[:space:]' < "$TMP/nop_reward.txt")"
  # 2. oracle check (must score 1)
  WORKSPACE_DIR="$TMP" bash "$task/solution/solve.sh"
  WORKSPACE_DIR="$TMP" REWARD_FILE="$TMP/oracle_reward.txt" bash "$task/tests/test.sh"
  ORC="$(tr -d '[:space:]' < "$TMP/oracle_reward.txt")"
  echo "$(basename "$task"): nop=$NOP oracle=$ORC"
  if [ "$NOP" = "0" ] && [ "$ORC" = "1" ]; then PASS=$((PASS+1)); fi
  rm -rf "$TMP"
done
echo "SUMMARY: $PASS/$TOTAL passed (nop=0 & oracle=1)"
[ "$PASS" -eq "$TOTAL" ]
