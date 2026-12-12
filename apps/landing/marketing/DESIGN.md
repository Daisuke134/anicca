# Anicca consumer homepage

Scope: `/` and `/en` show the English homepage, `/ja` the Japanese homepage. The homepage answers what the iPhone app does and offers one primary action: download directly from the App Store. Keep marketing language useful and modest; copy only claims supported by the published store listing. Do not represent research, betas or unreleased features as product behavior. Do not show unpublished screens as proof of delivery.

| Reference | Pattern applied | Left out |
| --- | --- | --- |
| [Meta Muse](https://muse.ai/) | One short promise, then a plain description and a direct action | All reference assets, rotating claims and motion unrelated to the task |
| [Duolingo](https://www.duolingo.com/) | Mascot-led hierarchy and a large button with a visible pressed state | Its brand, characters, language and color palette |

Use Anicca's own mascot on pale green, with forest green as the primary action color. A 54px press target, 20–24px side padding and 10px icon gap keep the label readable. Keep keyboard focus visible. The short button feedback respects reduced motion. Desktop places the copy and mascot side by side; mobile places the mascot above the copy, leaving space for the complete store button within 320×568.

Retain one compact research link to `/blog/manager` and the existing `#research` anchor. Research articles, benchmark documentation and the dashboard are unchanged. Do not put research process, population, cloud execution, history or tooling cards on these homepages. Keep `/affirmation-app` and its redirects in place for external inbound traffic; it is not an intermediate stop for a homepage install. Preserve `/ja`, canonical, hreflang, the app campaign defaults and incoming campaign override. Do not edit terms or privacy text.

Release checks: both locales and English root render; no horizontal overflow or missing icon; direct Apple app ID `6755129214` on both primary buttons; retained research and legal links; production workflow build and publish pin the same reviewed source SHA. Compare deployed mobile screenshots and read the public route manifest after successful deploy. A local build or a source merge alone is not a release.
