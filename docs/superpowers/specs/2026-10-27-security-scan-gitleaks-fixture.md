# Security Scan historical fixture fingerprint

## Goal

Restore the full-history Gitleaks gate without hiding current findings or broad classes of secrets.

## Finding

The Security Scan's current-tree Gitleaks step passes, while the full-history step reports one `generic-api-key` match at line 30 of a historical Maritime billing HTTP test fixture, commit `010a4f31363056b2206526187c457588c93d4c31`. The matched field is a test request's idempotency key; the current tree no longer contains that test file. TruffleHog's verified-history step passes.

## Scope

- Add only the exact commit/path/rule/line fingerprint to `.gitleaksignore`.
- Record the test-only source review in the existing security baseline evidence, without copying the matched value.
- Keep both current-tree and `--all` full-history Gitleaks scans unchanged.

## Acceptance

## Progress

- Added only the exact commit/path/rule/line fingerprint to `.gitleaksignore` and documented the test-fixture review without copying the matched value.
- `python3 scripts/security/test_sec_scan_contract.py`: 5 tests passed.
- `gitleaks dir . --config .gitleaks.toml --no-banner --redact -v`: passed (no leaks).
- Targeted `gitleaks git` scan of commit `010a4f31363056b2206526187c457588c93d4c31`: passed (1 commit scanned; no leaks).
- Remaining: PR CI including the unchanged full-history `--all` scan, merge by PR, then green Security Scan readback on main.

## Sangha Gift local completion flag

The full-history check in run 52734529971 scans all refs. Commit `8648a8e25e2ca37af33ffc2bfc299f5209545b0b` adds one Boolean UserDefaults key in `apps/mobile/anicca-ios/aniccaios/V13/Elder/SanghaGift.swift` at line 15. The app reads and writes it locally to suppress repeat joins. It does not authenticate a request. The source branch already names the storage flag explicitly in `1881d35f40`.

Use only the exact historical `generic-api-key` fingerprint already reviewed on that branch. Keep current-tree, full-history and unrelated key checks intact. The same single-commit check must report one finding before the change and none after it. Confirm the full scan in CI.
