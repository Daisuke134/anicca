# aniccaai.com page rules

What a page says, how it is laid out and how it is checked. Colors, text sizes, corners, spacing and controls come from Astryx, Meta's open-source design system, through the `anicca-web` theme: read [`DESIGN.md`](../../../DESIGN.md) at the repository root first. Anicca is a Buddhist company, so the site has the same cream page, serif headings and one robe-colored action as the app, with pill buttons. The pages still have their old black, white and blue; move a page when you change it. The values are in [`anicca-web.mjs`](../../../design/astryx/theme/anicca-web.mjs), and new page styles use [`anicca-web.tokens.css`](../../../design/astryx/dist/anicca-web.tokens.css).

## App home, EN and JA

Keep the welcome page focused on Buddhist practice and one iPhone app. Make the preview version visible before the first install link while the store offers an older version. Show three real localized stills, always preserve the full aspect ratio, and keep all three accessible at phone widths. Use a single campaign through both install links and language changes. Provide working keyboard focus and reduced motion. Leave survey recruitment, autoplay, game teasers and sales of consulting services outside this page.

Keep the app's existing `#surfaces` destination in the footer. Keep old research bookmarks pointing to real evidence on the separate comparison page. Never equate a prediction error or a click with relief.

Check 320–1440px, zoom, keyboard, no JavaScript and reduced motion. Verify each exported hash and inspect the images after deployment. [Release checks](README.md#release-checks-for-the-app-homepage) define which design owns each test. Keep historical tests unchanged and run them on the design they describe. Apply all shared checks, all new checks and the active publication gate to the release candidate. Report both results separately.

## Earlier dashboard design and research references

A visitor can see four real screens by scrolling, go directly to a chapter, open the App Store or choose a walkthrough. Keep the hero centered with one main action, open spacing and real Anicca artwork. No questionnaire, seven-day prompts, study recruitment or future release placeholders belong on the public home. Preserve dated reviews separately. Never infer relief from ratings or scenario accuracy.

Use a warm reading surface for research. Lead with a comparable decision task. Offer a shareable Manager model card and two illustrated studies with methods, denominators, limitations and source links. Keep the historical visit experiment collapsed and explicitly report missing GPT responses. Use original figures and Anicca assets. Check 320, 390, 768 and 1440 px widths in both languages, reduced motion, keyboard navigation, links, tracking and hashes before publishing.

### Matched GPU comparison, December 15 JST

Keep the existing CPU ranking intact. Directly after it, show Manager v4 and its
unadapted Qwen3-4B base on a separate scale with the same 60 English v2 scenarios.
Show decisions and median inference in each language, no claim about relief or
end-to-end calls. Expand to inspect six categories. NVIDIA L4 denotes the hardware.
An independent 1,000-case evaluation is still outstanding. Reconcile the two
receipts with the summary before publishing. Check phone and desktop widths.

## 2026-12-15 · One conversation across settings

Keep the iPhone action. Put the open platform story and a visual task leaderboard ahead of the long walkthrough, with direct, shareable links to both language versions of the benchmark article. Show the limits of current client support, role of Manager and its two replies plus silence, and what counts as real relief. Cover stage comedy, live streams, social, radio, podcasts, private chat, independent agents, ads, public services and companies. Use a dated metric with explicit units, or name the missing test. Never assign a host's performance to the app. Replace the old mixed-language review policy with faithful labelled translations pinned to the same original dates and storefront.

Publish one ranking per comparable task and protocol. Show all entrants in the measured field, ties, sample, direction, source, leading result and failures. Keep outside reports and unmatched systems separate. Do not backfill missing results. Validate open navigation on mobile, route integrity and review provenance before releasing either locale.
