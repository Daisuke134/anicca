#!/bin/sh
# Bumps CFBundleShortVersionString ($(MARKETING_VERSION)) for every target of aniccaios
# in one step, and refuses versions that App Store Connect has already approved.
#
# Usage: bash scripts/bump-ios-version.sh <X.Y.Z>
#
# Why: Xcode Cloud sets CFBundleVersion ($(CURRENT_PROJECT_VERSION)) from the build run
# number, but it never bumps the marketing version. Re-archiving an approved version
# fails at "Prepare build for App Store Connect" with ITMS-90186 / ITMS-90062
# (builds 858-861, 2026-12-04/05 - see docs/xcode-cloud-archive-failures.md).
#
# When App Store Connect approves a version, add it to RELEASED-VERSIONS.txt in the same
# release PR; ci_scripts/ci_pre_xcodebuild.sh uses that list to fail fast.
set -eu

usage() {
  printf '%s\n' "usage: bash scripts/bump-ios-version.sh <X.Y.Z>" >&2
  exit 2
}

[ $# -eq 1 ] || usage
new_version=$1

printf '%s' "$new_version" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+$' || {
  printf '%s\n' "error: '$new_version' is not a X.Y.Z version" >&2
  usage
}

app_dir=$(CDPATH= cd "$(dirname "$0")/.." && pwd)
project_file="$app_dir/aniccaios.xcodeproj/project.pbxproj"
released_file="$app_dir/RELEASED-VERSIONS.txt"

[ -f "$project_file" ] || { printf '%s\n' "error: $project_file not found" >&2; exit 1; }

current=$(sed -n 's/^[[:space:]]*MARKETING_VERSION = \(.*\);$/\1/p' "$project_file" | sort -u | head -n 1)
[ -n "$current" ] || { printf '%s\n' "error: no MARKETING_VERSION found in $project_file" >&2; exit 1; }

if [ -f "$released_file" ] && awk '!/^[[:space:]]*#/ && NF {print $1}' "$released_file" | grep -Fx -- "$new_version" >/dev/null 2>&1; then
  printf '%s\n' "error: $new_version is already approved on App Store Connect (listed in RELEASED-VERSIONS.txt)." >&2
  printf '%s\n' "App Store Connect closes an approved train, so builds of $new_version are rejected (ITMS-90186)." >&2
  exit 1
fi

is_greater=$(awk -v a="$new_version" -v b="$current" 'BEGIN {
  n = split(a, A, "."); m = split(b, B, ".");
  for (i = 1; i <= 3; i++) {
    x = (i <= n) ? A[i] + 0 : 0; y = (i <= m) ? B[i] + 0 : 0;
    if (x > y) { print "yes"; exit }
    if (x < y) { print "no"; exit }
  }
  print "no"
}')
if [ "$is_greater" != "yes" ]; then
  printf '%s\n' "error: $new_version is not higher than the current MARKETING_VERSION ($current)." >&2
  exit 1
fi

tmp_file=$(mktemp "${project_file}.XXXXXX")
trap 'rm -f "$tmp_file"' EXIT
awk -v v="$new_version" '{ if ($0 ~ /^[[:space:]]*MARKETING_VERSION = .*;$/) sub(/MARKETING_VERSION = .*;/, "MARKETING_VERSION = " v ";"); print }' "$project_file" > "$tmp_file"
chmod 644 "$tmp_file"
mv -f "$tmp_file" "$project_file"
trap - EXIT

settings=$(grep -c '^[[:space:]]*MARKETING_VERSION = '"$new_version"';$' "$project_file")
remaining=$(sed -n 's/^[[:space:]]*MARKETING_VERSION = \(.*\);$/\1/p' "$project_file" | sort -u | grep -vx -- "$new_version" || true)

printf '%s\n' "MARKETING_VERSION $current -> $new_version ($settings build settings updated)"
if [ -n "$remaining" ]; then
  printf '%s\n' "error: these build settings still carry another version: $remaining" >&2
  exit 1
fi

printf '%s\n' ""
printf '%s\n' "Next:"
printf '%s\n' "  1. Commit the project file with the feature change, e.g."
printf '%s\n' "     git commit -am 'Release $new_version: <what ships>'"
printf '%s\n' "  2. Push to main so the Xcode Cloud 'Default' workflow archives it."
printf '%s\n' "     Xcode Cloud sets CFBundleVersion from the run number; no build-number edit is needed."
printf '%s\n' "  3. When App Store Connect approves $new_version, add it to RELEASED-VERSIONS.txt."
