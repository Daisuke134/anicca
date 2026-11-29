# products/anicca-products

Merged on 2026-11-30 from `Daisuke134/anicca-products` with full git history (`git subtree add`, owner decision t4521u: two repos only —
private `Daisuke134/anicca-ops` for credentials + team ops, public `Daisuke134/anicca` for all public code/products).

- Source commit merged: `1511d0ccc687479cf6b6dab8f9dde248ca6d0bc1` (anicca-products `main`).
- Sync newer anicca-products commits until cutover: `git subtree pull --prefix=products/anicca-products https://github.com/Daisuke134/anicca-products.git main`
- Before merge: gitleaks 8.30.1 over history + tree — no live credential (fixtures, placeholders, public client SDK keys only; fingerprints in `/.gitleaksignore`).
  The owner's real phone number was replaced with a synthetic one; remaining public contact/fixture PII shapes are fingerprinted in `/.pii-shape-allowlist`.
- Two dangling absolute symlinks to a Mac path were dropped (OSS self-contained gate).

Deploy cutover status (aniccaai.com Netlify build, open-metrics, heartbeat, ebook workflows) is tracked in
`Daisuke134/anicca-ops` `team/TWO-REPOS.md`. The workflows under `products/anicca-products/.github/workflows/` are inert here
until they are ported to `/.github/workflows/products-*.yml`.
