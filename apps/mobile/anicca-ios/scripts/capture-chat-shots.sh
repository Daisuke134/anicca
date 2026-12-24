#!/bin/bash
# Manual listing run. Reuse the Release build, never the simulator or chat.
set -euo pipefail
cd "$(dirname "$0")/.."
invalid() { echo 'Unsupported listing language' >&2; exit 2; }
case "${1:-}" in
  remaining) languages=(en es fr de pt-BR) ;;
  ''|*,|*$'\n'*) invalid ;;
  *) IFS=, read -r -a languages <<< "$1" ;;
esac
seen=,
for lang in "${languages[@]}"; do
  case "$lang" in ja|en|es|fr|de|pt-BR) ;; *) invalid ;; esac
  [[ $seen != *",$lang,"* ]] || invalid
  seen+="$lang,"
done
mode="${ANICCA_LISTING_MODE:-reply}"
case "$mode" in reply|no-send) ;; *) invalid ;; esac
command -v xcbeautify >/dev/null || { echo 'Missing xcbeautify' >&2; exit 1; }
work=$(mktemp -d "${RUNNER_TEMP:?}/chat-listing.XXXXXXXX")
mkdir listing
git rev-parse HEAD > listing/source.txt
runtime=$(xcrun simctl list runtimes available --json 2>/dev/null | python3 -c '
import json, sys
print([x["identifier"] for x in json.load(sys.stdin)["runtimes"] if x["name"].startswith("iOS")][-1])')
test_args=(-project aniccaios.xcodeproj -scheme aniccaios -testPlan OnboardingTap
           -configuration Release -derivedDataPath "$work/build"
           -only-testing:aniccaiosUITests/ChatListingTests/testNewChat
           -parallel-testing-enabled NO CODE_SIGNING_ALLOWED=NO)
if [[ "${GITHUB_REF:-}" == refs/tags/r02-qa-gallery-1.12.8-202612241450-r2 ]]; then
  [[ "$mode" == no-send ]] || exit 2
  test_args+=(MARKETING_VERSION=1.12.8 CURRENT_PROJECT_VERSION=202612241450 INFOPLIST_KEY_ANICCA_PROXY_BASE_URL=http://127.0.0.1:9)
fi
echo "Building chat listing tests for $runtime"
xcodebuild build-for-testing "${test_args[@]}" -destination 'generic/platform=iOS Simulator' -quiet

capture_failed() {
  echo "::error::Listing ($lang) stage=$1 exit=$2${3:-} script_line=${BASH_LINENO[0]}"
  exit "$2"
}

capture() (
  set -euo pipefail
  lang=$1
  result="$work/$lang.xcresult"
  udid=$(xcrun simctl create "Listing-$lang" com.apple.CoreSimulator.SimDeviceType.iPhone-15-Pro-Max "$runtime" 2>/dev/null) || capture_failed create "$?"
  trap 'xcrun simctl shutdown "$udid" >/dev/null 2>&1 || true; xcrun simctl delete "$udid" >/dev/null 2>&1 || capture_failed delete "$?"' EXIT
  xcrun simctl bootstatus "$udid" -b >/dev/null 2>&1 || capture_failed bootstatus "$?"
  xcrun simctl status_bar "$udid" override --time '9:41' --batteryState charged --batteryLevel 100 >/dev/null 2>&1 || capture_failed status_bar "$?"
  # Allow only source locations through. Preserve xcodebuild's status via pipefail.
  NSUnbufferedIO=YES TEST_RUNNER_ANICCA_LISTING_LOCALE="$lang" TEST_RUNNER_ANICCA_LISTING_MODE="$mode" xcodebuild test-without-building "${test_args[@]}" \
    -destination "platform=iOS Simulator,id=$udid" -resultBundlePath "$result" 2>&1 |
    xcbeautify --renderer github-actions 2>&1 |
    sed -nE "s@^::error file=([^,]*/)?ScreenshotTests\.swift,line=([0-9]+)(,|::).*@::error file=apps/mobile/anicca-ios/aniccaiosUITests/ScreenshotTests.swift,line=\2::Listing assertion ($lang) stage=test swift_line=\2@p" 2>/dev/null ||
    capture_failed test "$?" " xcodebuild=${PIPESTATUS[0]} xcbeautify=${PIPESTATUS[1]} sed=${PIPESTATUS[2]}"
  xcrun xcresulttool get test-results summary --path "$result" 2>/dev/null > "$work/$lang.json" || capture_failed summary "$?"
  python3 scripts/verify-onboarding-result.py "$work/$lang.json" >/dev/null 2>&1 || capture_failed verify "$?"
  xcrun xcresulttool export attachments --path "$result" --output-path "$work/$lang" >/dev/null 2>&1 || capture_failed attachments "$?"
  python3 scripts/export-chat-shots.py "$work/$lang" "listing/$lang" "$mode" >/dev/null 2>&1 || capture_failed export "$?"
)

status=0
for lang in "${languages[@]}"; do
  echo "Checking fresh chat ($lang)"
  # Keep errexit in the worker even when a previous language failed.
  capture "$lang" &
  if wait "$!"; then
    echo "$lang passed"
  else
    echo "::error::Listing capture failed ($lang)"
    status=1
  fi
done
exit "$status"
