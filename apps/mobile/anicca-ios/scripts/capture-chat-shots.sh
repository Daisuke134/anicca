#!/bin/bash
# Manual listing run. Reuse the Release build, never the simulator or chat.
set -euo pipefail
cd "$(dirname "$0")/.."
case "${1:-}" in
  ja|en|es|fr|de|pt-BR) languages=("$1") ;;
  remaining) languages=(en es fr de pt-BR) ;;
  *) echo 'Unsupported listing language' >&2; exit 2 ;;
esac
work=$(mktemp -d "${RUNNER_TEMP:?}/chat-listing.XXXXXXXX")
mkdir listing
git rev-parse HEAD > listing/source.txt
runtime=$(xcrun simctl list runtimes available --json | python3 -c '
import json, sys
print([x["identifier"] for x in json.load(sys.stdin)["runtimes"] if x["name"].startswith("iOS")][-1])')
test_args=(-project aniccaios.xcodeproj -scheme aniccaios -testPlan OnboardingTap
           -configuration Release -derivedDataPath "$work/build"
           -only-testing:aniccaiosUITests/ChatListingTests/testNewChat
           -parallel-testing-enabled NO CODE_SIGNING_ALLOWED=NO)
echo "Building chat listing tests for $runtime"
xcodebuild build-for-testing "${test_args[@]}" -destination 'generic/platform=iOS Simulator' -quiet

capture() (
  set -euo pipefail
  lang=$1
  result="$work/$lang.xcresult"
  udid=$(xcrun simctl create "Listing-$lang" com.apple.CoreSimulator.SimDeviceType.iPhone-15-Pro-Max "$runtime")
  trap 'xcrun simctl shutdown "$udid" || true; xcrun simctl delete "$udid"' EXIT
  xcrun simctl bootstatus "$udid" -b
  xcrun simctl status_bar "$udid" override --time '9:41' --batteryState charged --batteryLevel 100
  TEST_RUNNER_ANICCA_LISTING_LOCALE="$lang" xcodebuild test-without-building "${test_args[@]}" \
    -destination "platform=iOS Simulator,id=$udid" -resultBundlePath "$result" -quiet
  xcrun xcresulttool get test-results summary --path "$result" > "$work/$lang.json"
  python3 scripts/verify-onboarding-result.py "$work/$lang.json"
  xcrun xcresulttool export attachments --path "$result" --output-path "$work/$lang"
  python3 scripts/export-chat-shots.py "$work/$lang" "listing/$lang"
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
