#!/bin/sh
# Xcode Cloud pre-build guard (runs before xcodebuild in the "Default" workflow).
#
# Xcode Cloud stamps CFBundleVersion from the build's run number, but nothing bumps
# CFBundleShortVersionString ($(MARKETING_VERSION)). Once Apple approves a version,
# App Store Connect closes that train for new build submissions, so the archive
# finishes and then "Prepare build for App Store Connect" fails with
#   ITMS-90186: Invalid Pre-Release Train - The train version 'X' is closed for new build submissions
#   ITMS-90062: ... CFBundleShortVersionString [X] ... must contain a higher version than
#               that of the previously approved version [X]
# Builds 858-861 (2026-12-04/05) died exactly this way after ~7 minutes of archiving;
# see docs/xcode-cloud-archive-failures.md.
#
# This guard turns that into a one-second failure that names the fix. It reads
# RELEASED-VERSIONS.txt next to the project, so it never needs App Store Connect access.
# Set ALLOW_CLOSED_TRAIN=1 in the workflow environment to override.
set -eu

app_dir=$(CDPATH= cd "$(dirname "$0")/.." && pwd)
project_file="$app_dir/aniccaios.xcodeproj/project.pbxproj"
released_file="$app_dir/RELEASED-VERSIONS.txt"

if [ ! -f "$project_file" ]; then
  printf '%s\n' "xcode-cloud pre-build guard: $project_file not found, skipping version check" >&2
  exit 0
fi

versions=$(sed -n 's/^[[:space:]]*MARKETING_VERSION = \(.*\);$/\1/p' "$project_file" | sort -u)
if [ -z "$versions" ]; then
  printf '%s\n' "xcode-cloud pre-build guard: no MARKETING_VERSION in project settings, skipping version check" >&2
  exit 0
fi

count=$(printf '%s\n' "$versions" | wc -l | tr -d ' ')
if [ "$count" -ne 1 ]; then
  printf '%s\n' "error: app targets disagree on MARKETING_VERSION:" >&2
  printf '%s\n' "$versions" | sed 's/^/  /' >&2
  printf '%s\n' "Every target (app, widget, notification service) must ship the same CFBundleShortVersionString." >&2
  printf '%s\n' "Fix: bash scripts/bump-ios-version.sh <X.Y.Z> rewrites them together." >&2
  exit 1
fi

version="$versions"
build=$(sed -n 's/^[[:space:]]*CURRENT_PROJECT_VERSION = \(.*\);$/\1/p' "$project_file" | sort -u | tr '\n' '/' | sed 's:/$::')

if [ ! -f "$released_file" ]; then
  printf '%s\n' "xcode-cloud pre-build guard: $released_file not found, skipping closed-train check (version $version, build ${build:-unknown})" >&2
  exit 0
fi

if awk '!/^[[:space:]]*#/ && NF {print $1}' "$released_file" | grep -Fx -- "$version" >/dev/null 2>&1; then
  if [ "${ALLOW_CLOSED_TRAIN:-0}" = "1" ]; then
    printf '%s\n' "xcode-cloud pre-build guard: MARKETING_VERSION $version is an approved version, continuing because ALLOW_CLOSED_TRAIN=1"
    exit 0
  fi
  printf '%s\n' "error: MARKETING_VERSION $version is already approved on App Store Connect, so its train is closed for new build submissions." >&2
  printf '%s\n' "Uploading this archive would fail at 'Prepare build for App Store Connect' with:" >&2
  printf '%s\n' "  ITMS-90186: Invalid Pre-Release Train - the train version '$version' is closed for new build submissions" >&2
  printf '%s\n' "  ITMS-90062: CFBundleShortVersionString [$version] must contain a higher version than the previously approved version [$version]" >&2
  printf '%s\n' "" >&2
  printf '%s\n' "Fix: bump the marketing version for every target, commit and push:" >&2
  printf '%s\n' "  bash scripts/bump-ios-version.sh <X.Y.Z>   # e.g. 1.11.6" >&2
  printf '%s\n' "Xcode Cloud keeps setting CFBundleVersion from the run number, so no build-number edit is needed." >&2
  printf '%s\n' "See docs/xcode-cloud-archive-failures.md (builds 858-861, 2026-12-04/05)." >&2
  exit 1
fi

printf '%s\n' "xcode-cloud pre-build guard: MARKETING_VERSION $version is not a released version, continuing (build ${build:-unknown})"
