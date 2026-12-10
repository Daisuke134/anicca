#!/usr/bin/env bash
# _shared/lib/load-instance-env.sh — SOURCED (never executed directly) by skill run.sh wrappers to
# load shared per-user secrets from the canonical Life Manager environment WITHOUT letting the
# file's own ANICCA_HOME assignment clobber the caller's per-instance ANICCA_HOME.
#
# Root cause (anicca-spawn-identity-resolution-fix, 2026-07-09): $HOME is the real, SHARED macOS home
# — every instance on one machine may source the SAME file — while ANICCA_HOME is per-instance
# identity. The shared environment may set its own ANICCA_HOME;
# sourcing it under `set -a` used to silently overwrite the caller's correct ANICCA_HOME wholesale,
# which broke self/spawn/run.sh's real identity resolution in production. Hand-copying the fix into
# each affected run.sh (self/spawn, self/spawn-child, economy/lending) let a 4th, unfixed instance
# slip through in review — this file is the single source of truth so that never recurs: any run.sh
# that needs these shared secrets sources THIS file instead of re-implementing the preamble.
#
# Usage (from a skill's run.sh):
#   . "$SKILL_DIR/../../_shared/lib/load-instance-env.sh"
# (or any equivalent path expression that resolves to this file — see call sites for examples).

# Export all variables defined in sourced .env files.
set -a

# Preserve caller's ANICCA_HOME so we can restore it after sourcing shared env.
_ANICCA_HOME_CALLER="${ANICCA_HOME:-}"

# Load Life Manager environment (may contain ANICCA_HOME, wallet vars, etc.).
_LIFE_MANAGER_ENV_FILE="${LIFE_MANAGER_ENV_FILE:-$HOME/.local/state/life-manager/.env}"
[ -f "$_LIFE_MANAGER_ENV_FILE" ] && . "$_LIFE_MANAGER_ENV_FILE"

# Restore caller's ANICCA_HOME if it was overridden by the sourced file.
[ -n "$_ANICCA_HOME_CALLER" ] && ANICCA_HOME="$_ANICCA_HOME_CALLER"
unset _ANICCA_HOME_CALLER _LIFE_MANAGER_ENV_FILE

# Ensure a wallet address is available. If not, generate a fresh wallet.
if [ -z "${ANICCA_WALLET_ADDRESS:-}" ] && [ -z "${WALLET_ADDRESS:-}" ]; then
  # Locate the wallet generation script relative to this file.
  _GEN_WALLET_SCRIPT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../scripts" && pwd)/gen-wallet.sh"
  if [ -x "$_GEN_WALLET_SCRIPT" ]; then
    # Generate wallet JSON; capture output.
    _WALLET_JSON="$("$_GEN_WALLET_SCRIPT")"
    # Extract address using jq (fallback to simple parsing if jq unavailable).
    if command -v jq >/dev/null 2>&1; then
      ANICCA_WALLET_ADDRESS="$(echo "$_WALLET_JSON" | jq -r .address)"
      ANICCA_WALLET_PRIVATE_KEY="$(echo "$_WALLET_JSON" | jq -r .private_key)"
      ANICCA_WALLET_PUBLIC_KEY="$(echo "$_WALLET_JSON" | jq -r .public_key)"
    else
      # Very naive fallback: strip surrounding JSON.
      ANICCA_WALLET_ADDRESS="$(echo "$_WALLET_JSON" | sed -n 's/.*\"address\":\"\?\([^\",]*\).*/\1/p')"
    fi
    echo "⚠️  Generated temporary wallet for this instance (address=${ANICCA_WALLET_ADDRESS})." >&2
  else
    echo "❗️ Unable to locate wallet generation script at $_GEN_WALLET_SCRIPT; wallet address remains unset." >&2
  fi
  unset _GEN_WALLET_SCRIPT _WALLET_JSON
fi

# Disable automatic export after sourcing.
set +a
