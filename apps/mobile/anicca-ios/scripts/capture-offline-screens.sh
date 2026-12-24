#!/bin/bash
# Real Release screens on fresh simulators, with no live chat, purchase or share.
# Usage: scripts/capture-offline-screens.sh ja,en   (Configs/*.xcconfig must exist)
# Output: listing-offline/<lang>/*.png. Screens taken before a failure are kept.
set -euo pipefail
cd "$(dirname "$0")/.."
case "${1:-}" in
  ja|en) languages=("$1") ;;
  ja,en) languages=(ja en) ;;
  *) echo 'Expected ja, en or ja,en' >&2; exit 2 ;;
esac
work=$(mktemp -d "${RUNNER_TEMP:-/tmp}/offline-screens.XXXXXXXX")
out=listing-offline
mkdir "$out"
git rev-parse HEAD > "$out/source.txt"
runtime=$(xcrun simctl list runtimes available --json | python3 -c '
import json, sys
print([x["identifier"] for x in json.load(sys.stdin)["runtimes"] if x["name"].startswith("iOS")][-1])')
test_args=(-project aniccaios.xcodeproj -scheme aniccaios -testPlan OnboardingTap
           -configuration Release -derivedDataPath "$work/build"
           -only-testing:aniccaiosUITests/OfflineScreensTests/testScreens
           -parallel-testing-enabled NO CODE_SIGNING_ALLOWED=NO
           INFOPLIST_KEY_ANICCA_PROXY_BASE_URL=http://127.0.0.1:9)
echo "Building for $runtime"
xcodebuild build-for-testing "${test_args[@]}" -destination 'generic/platform=iOS Simulator' -quiet

status=0
for lang in "${languages[@]}"; do
  echo "Capturing $lang"
  result="$work/$lang.xcresult"
  udid=$(xcrun simctl create "Screens-$lang" com.apple.CoreSimulator.SimDeviceType.iPhone-15-Pro-Max "$runtime")
  xcrun simctl bootstatus "$udid" -b >/dev/null
  xcrun simctl status_bar "$udid" override --time '9:41' --batteryState charged --batteryLevel 100
  code=0
  TEST_RUNNER_ANICCA_SCREENS_LOCALE="$lang" xcodebuild test-without-building "${test_args[@]}" \
    -destination "platform=iOS Simulator,id=$udid" -resultBundlePath "$result" > "$work/$lang.log" 2>&1 || code=$?
  xcrun xcresulttool get test-results summary --path "$result" > "$work/$lang.json" 2>/dev/null || true
  xcrun xcresulttool export attachments --path "$result" --output-path "$work/$lang" >/dev/null 2>&1 || true
  python3 scripts/export-offline-screens.py "$work/$lang" "$out/$lang" "$work/$lang.json" "$code" || status=1
  xcrun simctl shutdown "$udid" >/dev/null 2>&1 || true
  xcrun simctl delete "$udid" >/dev/null 2>&1 || true
done
exit "$status"
