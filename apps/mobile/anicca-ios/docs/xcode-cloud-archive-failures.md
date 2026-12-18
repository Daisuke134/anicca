# Xcode Cloud: "Preparing build for App Store Connect" failures

Status: root-caused 2026-12-06 from App Store Connect data and Apple's delivery emails.
Applies to the Xcode Cloud workflow `Default` (container `apps/mobile/anicca-ios/aniccaios.xcodeproj`,
branch `main`) of `Daisuke134/anicca`, app `Daily Affirmations - Anicca` (Apple ID 6755129214).

## Symptom

Builds 858, 859, 860 (2026-12-04) and 861 (2026-12-05) end as **FAILED** after ~7–8 minutes.
The archive itself succeeds, all three exports (App Store, ad-hoc, development) are produced,
and the only error is on the post-archive upload step:

```
ERROR | Preparing build for App Store Connect failed        (category: PrepareBuildForAppStoreConnect)
```

No build appears in App Store Connect for those run numbers: the newest builds are 857
(2026-11-28) and then 862, 863, 864 (all `processingState: VALID`).

## Root cause

`CFBundleShortVersionString` (`$(MARKETING_VERSION)`) was still **1.11.3** while archiving
re-runs of an already approved release. Apple closes a train once its version is approved, so
App Store Connect rejects the upload during "Prepare build for App Store Connect". Apple's
delivery emails (from `no_reply@email.apple.com`) state it exactly:

| Build | Email sent (UTC) | Error |
| --- | --- | --- |
| 858 | 2026-12-04 13:46 | ITMS-90186 + ITMS-90062 |
| 859 | 2026-12-04 14:28 | ITMS-90186 + ITMS-90062 |
| 860 | 2026-12-04 14:33 | ITMS-90186 + ITMS-90062 |
| 861 | 2026-12-05 07:14 | ITMS-90186 + ITMS-90062 |

```
ITMS-90186: Invalid Pre-Release Train - The train version '1.11.3' is closed for new build submissions
ITMS-90062: This bundle is invalid - The value for key CFBundleShortVersionString [1.11.3] in the
            Info.plist file must contain a higher version than that of the previously approved
            version [1.11.3].
```

Timeline that confirms it:

| Run | Commit | `MARKETING_VERSION` in that commit | Build in App Store Connect |
| --- | --- | --- | --- |
| 857 | f9b042f | 1.11.3 | 857 VALID (2026-11-28, before 1.11.3 was approved) |
| 858–860 | dbef1f6 | 1.11.3 | none (rejected) |
| 861 | 9dd3b8e | 1.11.3 | none (rejected) |
| 862 | 8e813a2 (after 6c33075 bumped 1.11.3 → 1.11.4) | 1.11.4 | 862 VALID |
| 863 | 34d2a19 | 1.11.4 | 863 VALID |
| 864 | 08faf8d | 1.11.5 | 864 VALID |

`6c33075` ("Release 1.11.4 (build 862): bump MARKETING_VERSION 1.11.3->1.11.4") is the change
that ended the failure: the next run uploaded successfully.

## What was ruled out

- **`ITSAppUsesNonExemptEncryption`** – already `<false/>` in `aniccaios/Info.plist`; missing
  export compliance does not fail this step anyway (it leaves a build in "Missing Compliance").
- **Build number not incremented** – Xcode Cloud stamps `CFBundleVersion` from the run number
  itself; the archives are named "Build 858"/"Build 861" and no duplicate-number error appears.
- **Entitlements / provisioning / signing** – the Archive and all three Export steps succeeded
  and produced signed IPAs (`aniccaios 1.11.3 app-store.zip`, 31.3 MB).
- **Certificate expiry** – `GET /v1/certificates` shows the distribution certificates valid until
  2027-04-27, 2027-06-23 and 2027-10-23 (earliest development certificate 2026-12-28).

## Prevention in this repo

- `RELEASED-VERSIONS.txt` – approved versions of this app ID.
- `ci_scripts/ci_pre_xcodebuild.sh` – Xcode Cloud pre-build guard: fails in about a second, with
  the ITMS text and the fix, when `MARKETING_VERSION` is a version listed as released. It also
  fails when targets disagree on the marketing version. Override with `ALLOW_CLOSED_TRAIN=1`.
- `scripts/bump-ios-version.sh <X.Y.Z>` – bumps `MARKETING_VERSION` for every target, refuses
  already-approved or non-increasing versions.
- `scripts/tests/test_ci_pre_xcodebuild_guard.py` – tests for the guard.

Release rule: bump `MARKETING_VERSION` in the release PR, and add the version to
`RELEASED-VERSIONS.txt` once App Store Connect approves it.

## Diagnosing the next failure

App Store Connect API (Xcode Cloud section) answers what the Xcode Cloud UI shows:

```
GET /v1/ciProducts/{id}/workflows                       -> workflow, container path, branch rules
GET /v1/ciWorkflows/{id}/buildRuns?sort=-number         -> run numbers, state, commit
GET /v1/ciBuildRuns/{runId}/actions                     -> ARCHIVE / TEST actions and status
GET /v1/ciBuildActions/{actionId}/issues                -> ERROR lines (category names the step)
GET /v1/ciBuildActions/{actionId}/artifacts             -> LOG_BUNDLE (downloadUrl), archives, exports
GET /v1/builds?filter[app]=6755129214&sort=-uploadedDate -> what actually reached App Store Connect
GET /v1/apps/6755129214/appStoreVersions                -> which version strings are approved / open
```

## Known remaining issue (not this failure)

Runs 862, 863 and 864 have `ARCHIVE SUCCEEDED` and produce VALID builds, but the run still ends
FAILED because the workflow's `TEST` action "TestFlight External Testing - iOS" reports:

```
ERROR | Beta app review submission failed (Please try again later.)      (category: Deployment)
```

That is the external-tester beta app review submission configured on the workflow, not the app
binary; it needs a decision on the workflow's external testing setup.
