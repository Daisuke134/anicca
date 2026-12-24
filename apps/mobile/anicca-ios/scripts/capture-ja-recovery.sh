#!/bin/bash
# Source-identical 1.12.8 JA only; one new simulator, no user's account, no provider prompt.
set -euo pipefail
cd "$(dirname "$0")/.."
[[ "${GITHUB_REF:-}" == refs/tags/r02-qa-gallery-1.12.8-202612241450-ja-r4 ]] || exit 2
work=$(mktemp -d "${RUNNER_TEMP:?}/ja-recovery.XXXXXXXX")
mkdir listing
git rev-parse HEAD > listing/source.txt
runtime=$(xcrun simctl list runtimes available --json 2>/dev/null | python3 -c '
import json,sys
print([x["identifier"] for x in json.load(sys.stdin)["runtimes"] if x["name"].startswith("iOS")][-1])')
test_args=(-project aniccaios.xcodeproj -scheme aniccaios -testPlan OnboardingTap
           -configuration Release -derivedDataPath "$work/build"
           -only-testing:aniccaiosUITests/ChatListingTests/testNewChat
           -parallel-testing-enabled NO CODE_SIGNING_ALLOWED=NO
           MARKETING_VERSION=1.12.8 CURRENT_PROJECT_VERSION=202612241450
           INFOPLIST_KEY_ANICCA_PROXY_BASE_URL=http://127.0.0.1:9
           INFOPLIST_KEY_POSTHOG_API_KEY=offline-qa-unassigned
           INFOPLIST_KEY_MIXPANEL_TOKEN=REPLACE_ME INFOPLIST_KEY_REVENUECAT_API_KEY=REPLACE_ME)
echo "JA recovery build-for-testing"
xcodebuild build-for-testing "${test_args[@]}" -destination 'generic/platform=iOS Simulator' -quiet > "$work/build.log" 2>&1 || { echo "::error::JA build failed"; exit 1; }
app_plists=()
for plist in "$work"/build/Build/Products/*-iphonesimulator/*.app/Info.plist; do
  [[ -f "$plist" ]] || continue
  [[ "$(plutil -extract CFBundleIdentifier raw "$plist" 2>/dev/null)" == ai.anicca.app.ios ]] || continue
  app_plists+=("$plist")
done
[[ ${#app_plists[@]} == 1 ]] || exit 1
plist="${app_plists[0]}"
[[ "$(plutil -extract ANICCA_PROXY_BASE_URL raw "$plist")" == "http://127.0.0.1:9" ]]
[[ "$(plutil -extract POSTHOG_API_KEY raw "$plist")" == offline-qa-unassigned ]]
[[ "$(plutil -extract MIXPANEL_TOKEN raw "$plist")" == REPLACE_ME ]]
[[ "$(plutil -extract REVENUECAT_API_KEY raw "$plist")" == REPLACE_ME ]]
echo "JA non-production app verified; fresh simulator"
udid=$(xcrun simctl create Listing-JA-Recovery com.apple.CoreSimulator.SimDeviceType.iPhone-15-Pro-Max "$runtime" 2>/dev/null)
trap 'xcrun simctl shutdown "$udid" >/dev/null 2>&1 || true; xcrun simctl delete "$udid" >/dev/null 2>&1 || true' EXIT
xcrun simctl bootstatus "$udid" -b >/dev/null 2>&1
xcrun simctl status_bar "$udid" override --time '9:41' --batteryState charged --batteryLevel 100 >/dev/null 2>&1
result="$work/ja.xcresult"
code=0
echo "JA test-without-building"
TEST_RUNNER_ANICCA_LISTING_LOCALE=ja TEST_RUNNER_ANICCA_LISTING_MODE=no-send xcodebuild test-without-building "${test_args[@]}" \
  -destination "platform=iOS Simulator,id=$udid" -resultBundlePath "$result" > "$work/ja.log" 2>&1 || code=$?
# Never publish raw XCTest logs or alert labels; allow only numeric source lines.
sed -nE 's@^.*ScreenshotTests\.swift:([0-9]+):.*error:.*@::error file=apps/mobile/anicca-ios/aniccaiosUITests/ScreenshotTests.swift,line=\1::JA assertion@p' "$work/ja.log"
xcrun xcresulttool get test-results summary --path "$result" > "$work/ja.json" 2>/dev/null || true
xcrun xcresulttool export attachments --path "$result" --output-path "$work/ja" >/dev/null 2>&1 || true
python3 scripts/export-ja-recovery.py "$work/ja" listing/ja "$work/ja.json" "$code"
