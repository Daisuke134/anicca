# Approved Manager marketing pages

Production candidates based on the English-first design explicitly accepted on 2026-10-18. **This is a route package, not a complete site export.**

The [startup context](../../../.agents/startup-context.json) records the retirement of Life Manager on 2026-12-07. The English `/lm` route retains a noindex evidence page. The [release verifier](../../../products/anicca-products/apps/landing/scripts/apply-lm-retirement-evidence.mjs) rejects links, forms, scripts and payment destinations in that source. The Japanese template is a separate file. Check live redirects independently of the route manifest.

`route-manifest.json` maps source files to public routes, export paths and SHA-256 hashes. Run `node apps/landing/marketing/scripts/verify-home-contracts.mjs` from the repository root.

## Products catalog source and availability

The public `/dais` and `/dais/ja` product listings are authored in `pages/products-en.html` and `pages/products.html` and published through the pinned overlay. Keep web-product entries in these canonical templates, not in the duplicate Next.js `DaisBody` source in `anicca-products`. A product can appear before its service opens only when the card labels that status accurately in both locales and links to its real route. For AI Monk Factory, use “preparing to open” / “公開準備中”; the catalog entry does not claim generation, Instagram publishing, or Checkout readiness.

Do not deploy this directory as the whole website: it would omit the other products, blog, legal pages, assets and serverless functions. Publish reviewed candidates by updating both immutable overlay pins and both verified script SHA checks to the same source revision. Retain all unrelated routes, Netlify redirects/functions, the Calendar/Stripe onboarding/billing, and the money-path smoke/rollback. Verify the live `/lm` response after the production workflow completes.

The existing full site and production path were inspected read-only in `Daisuke134/anicca-products`. Its main-branch deploy workflow identifies the source/build/publish sequence, and the public response hash matches the workflow's pinned overlay. A direct Netlify deploy-ID/API readback was not available in this session.

Current environment: GitHub source and PR write access works; no direct Netlify administration surface is available. This does not block publishing: update the workflow's immutable overlay revision through the existing GitHub deployment path, then verify the public response. Do not create another Sites project or change DNS as a substitute for updating the existing domain.

Current order/state: repository's unified SSOT. Implementation outline: `docs/superpowers/plans/2026-10-18-manager-website-production.md`.


## Public founder profile and resume

Keep the sequence of projects in both introductions, including Everfocus. Omit accelerator batch labels from project names in public copy. An application does not establish admission. Check both languages in the visible introduction, description, Open Graph metadata and structured profile.

The public-only factual input is `content/founder.json`. It generates `/about`,
`/about/ja`, and `/cv.pdf` through `python scripts/render-founder.py` (Python 3,
ReportLab, and Liberation Sans fonts at `/usr/share/fonts/truetype/liberation` on Linux). These are separate from employer-specific
application resumes; never copy personal phone numbers, private email addresses,
addresses, application answers, confidential customer details, or credentials here.

For an authorized update, reconcile the latest verified accomplishments with their
public evidence and preserve qualifications and unresolved outcomes. Update both
language entries, regenerate the HTML and PDF, visually inspect the PDF, then run
`node scripts/verify-home-contracts.mjs`. The renderer refreshes all route-manifest hashes.
The PDF is deterministic for the same factual input and renderer dependencies.
Do not use a new scheduler: maintain these artifacts in the existing reviewed
website/content-update workflow. Changing a resume or profile does not authorize
contacting employers or sending applications.

The immutable overlay must verify the profile pages and PDF before writing any
marketing output. Preserve the full site's product routes, articles, legal pages,
Netlify functions, and money-path smoke/rollback. Publish only a reviewed immutable
source revision through the existing publisher; coordinate its release lease and
retain the current blog renderer/content pins. Inspect desktop/mobile preview,
PDF links and public-only contact, then verify live routes and release identity.

Track-record preservation: before updating, compare each accomplishment and link
against the prior verified resume. Keep concrete delivery scope, contribution,
conference representation, product launches and measured results. Do not replace
these with generic job descriptions or remove them merely to fit one page. The
public CV may span multiple pages. Preserve historical periods and attribution;
conference attendance/reporting is not paper acceptance, team delivery is not
sole authorship, and historical revenue is not recurring revenue or profit.

## Home and benchmark navigation

The English home at `/` and `/en` and the Japanese home at `/ja` introduce the Anicca Buddhist app. The three localized screenshots show the morning teaching, daily practice and reflection in 1.13.0. Use the approved first three store images for each language at `/home/app-1130-{en,ja}-{1,2,3}.webp`. The landing project supplies these files. Version 1.13.0 is available in the [Japanese](https://apps.apple.com/jp/app/id6755129214) and [US](https://apps.apple.com/us/app/id6755129214) stores. Omit the prerelease notice and its `version-note` styling. Label the rating with its storefront and show the minimum iOS version listed by Apple. Keep the App Store destination, campaign forwarding, locale switch, reviews and FAQ intact. Check the three manifest hashes, the images and layout on both phone and desktop, and the exported pages with the landing project's release check before updating its pinned revision.

Keep detailed results on /managerbench and /managerbench/ja. Preserve old chart links and both languages. The comparison page ranks models within each task and keeps missing Manager results unranked. For article changes, run `python3 apps/landing/marketing/scripts/render-bench.py --articles-only` to update the two comparison pages and their manifest entries. The benchmark renderer does not own the current app homepages. Run the marketing tests before updating the publisher revision.

Keep the CPU and GPU ClingingBench v2 figure IDs stable. In both languages, the captions and JSON sources must link to the matching published aggregate and settings at a fixed revision. Explain how to check the CPU totals and sum the six GPU categories. Distinguish these checks from rescoring individual outputs and replaying the separate 260 historical rows.

The task overview follows search and category filters. Download the complete snapshot from the comparison page or read the embedded managerbench-data JSON. The export preserves task IDs, metric direction, units, samples, sources, notes, configuration names and original ranks. A rank is meaningful only within its task. Source licenses govern reuse. See benchmarks/managerbench/README.md for a local evaluation.

In the English and Japanese ManagerBench `#compare` sections, link to the online quote form at `/inquiry?offer=comparison` with the paid comparison preselected, alongside the existing email option. Verify both generated pages with `tests/benchmark-export.test.mjs`. The form and its submission handler belong to [the landing site](https://github.com/Daisuke134/anicca-products/pull/1277).

On both comparison pages, keep the model name, score and bar legible on narrow screens, including a 320px phone at 200% zoom. People who cannot open a mail link can copy the address and localized subject from the quote section. Display the same subject that the link prefills. Retain the four prompts, privacy reminder and paid services link. This comparison page update keeps the homepage, game and benchmark data unchanged.

## Earlier homepage references

The earlier homepage included the game and stream cards described below. These references document the previous layout and its iOS links. The current app homepages do not render those cards.

### River game

The previous homepages linked to the published Let Go game at #let-go. Show the original river frame from /home/let-go.jpg (landing public assets), the hold and release interaction and the optional play versus wait comparison. Ordinary play and device-only reflection stay separate from evaluation. Never infer relief from completion or media reach. Check both homepages and the immutable release after publication. The 30-second gameplay clip and the original mechanic follow the game's own walkthrough. No conversion baseline is available.

### Stream access

The previous homepages linked directly from the stream pilot card to Twitch, Twitch replays and the YouTube streams tab. The iOS menu also opens the streams tab. Avoid the channel /live redirect because it can send viewers to a stale waiting room. Keep the pilot status and label the [completed YouTube stream](https://www.youtube.com/watch?v=AxYXImQY-2o) as a replay in both languages. The links work without an Anicca account or player embeds. Platform access and replay availability may vary. Do not infer live status from the presence of a channel link.

Below Twitch and YouTube, the iOS chat menu links to the published comedy sketch and social post through the homepage activities section. Use https://aniccaai.com/ja#surfaces for Japanese and https://aniccaai.com/en#surfaces for the other five app languages. Localize the label in all six languages. Leave planned audio shows and research out of the invitation.

On /ja only, offer an optional private reflection in the stream card after the viewing links. Start only on request. After ten elapsed minutes, including time in the background, ask whether the viewer returned to what they wanted to do. Offer returned, not yet, felt worse, or decline. Every choice ends the reflection identically. Allow stopping throughout. Reloading resets the timer. Isolate the controls from page analytics in a scripts-only sandbox with inline content and no network access. Do not read or store the choice, send events, change URLs, embed a player, or infer benefit. Verify at mobile widths and check isolation with the publisher scripts applied.

## Release checks for the app homepage

Check each active contract against its owner. The home routes offer two App Store links for one product and preserve the campaign through the language switch. The pages show real screenshots, the Buddhist practice, reviews of the previous version and the FAQ. The comparison data and its evidence belong to the dedicated ManagerBench routes. Check every retained route and document separately. A test that expects the old research dashboard, game or stream card in the app homepage conflicts with the current publication check. Preserve regression coverage for disclosures, language, attribution and working links. Keep the old chart destinations on the comparison pages.

The dashboard home and the app home have incompatible calls to action. The original dashboard expects a research link above the fold. The published app template rejects that link. Running the old command against both the previous app home (`a7bd02405`) and the preview produces the same 52 failures. This is a record of the disagreement, never a failure allowance.

- Run all original tests at the last matching dashboard source `6f0d5b30abcf00ffcfb98f61b65dc2d8bc3dab7a`. Keep the original files intact. The fixed version must be available for the check.
- Bind only the dashboard-specific cases to that release. Route the shared checks in mixed files and every new test to the candidate. Keep byte checks, all comparison and portfolio pages, public media, consent and link handling under test. Test the current contact points, meaningful screenshots, local navigation and store attribution on the candidate, including links in the footer.
- Both versions must pass. Reject unexpected tests assigned to the previous version, a missing baseline, a broken app route and a stale exported page. The current export check uses the same app-first requirements as the products publisher. Do not deploy an archived page.
