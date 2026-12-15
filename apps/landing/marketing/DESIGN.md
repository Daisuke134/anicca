---
version: 2026-12-14
name: Anicca-Muse-design-analysis
reference_catalog: https://github.com/VoltAgent/awesome-design-md
reference_systems:
  - meta (VoltAgent/awesome-design-md/design-md/meta/DESIGN.md)
  - apple (VoltAgent/awesome-design-md/design-md/apple/DESIGN.md)
  - muse.ai (live CSS audit 2026-12-12)
description: >
  Anicca's public marketing design system follows the VoltAgent/awesome-design-md
  specification, fusing Meta's Optimistic monochrome product clarity (muse.ai) with
  Apple's gallery-first restraint. A stark #FCFCFC canvas alternates with a
  #f3f2ed evidence section. Use blue (#0064d4
  primary pill CTAs, #F5F5F7 neutral cards, #E9EAEB borders) with
  interactive blue (#0064E0 light / #4B93FF dark) reserved for links and focus
  rings. Zero decorative green gradients, zero neon badges, zero chrome clutter.

colors:
  canvas: "#fcfcfc"
  surface: "#ffffff"
  surface-soft: "#f5f5f7"
  surface-hover: "#e9eaeb"
  stage: "#111112"
  stage-card: "#1a1a1d"
  stage-hairline: "rgba(255, 255, 255, 0.12)"
  ink: "#111112"
  ink-button: "#0064d4"
  on-ink-button: "#ffffff"
  ink-secondary: "#444950"
  ink-muted: "#5d6c7b"
  hairline: "rgba(0, 0, 0, 0.09)"
  hairline-strong: "rgba(0, 0, 0, 0.18)"
  interactive: "#0064e0"
  interactive-on-dark: "#4b93ff"

typography:
  hero-display:
    fontFamily: "-apple-system, BlinkMacSystemFont, SF Pro Display, Inter, Hiragino Sans, Noto Sans JP, system-ui, sans-serif"
    fontSize: "clamp(38px, 6.1vw, 76px)"
    fontWeight: 700
    lineHeight: 1.08
    letterSpacing: "-0.045em"
  section-heading:
    fontSize: "clamp(28px, 4vw, 44px)"
    fontWeight: 700
    lineHeight: 1.12
    letterSpacing: "-0.04em"
  body:
    fontSize: "17px"
    fontWeight: 400
    lineHeight: 1.60

motion:
  ease-expo: "cubic-bezier(0.22, 1, 0.36, 1)"
  ease-spring: "cubic-bezier(0.34, 1.56, 0.64, 1)"
  gpu-properties-only: ["transform", "opacity"]
  reduced-motion: "prefers-reduced-motion: reduce disables all animations and transitions"
---

# Anicca Marketing Design System (`DESIGN.md`)

## Image-first home, EN and JA

Reference inspection on 2026-12-14 covered the Muse homepage, Boba's user survey, Ampersand's collaboration evaluation and Persimmon's behavioral tests. [Daily checklist](../../../docs/superpowers/specs/2026-12-14-home-design-evals.md) and [evidence contract](../../../docs/superpowers/specs/2026-12-14-product-evidence.md) apply together.

- Keep one clear promise about loosening fixation, a concrete everyday example, the original mascot and one primary App Store action in the hero. No simulated testimonial or unsupported efficacy claim.
- Use a light, spacious walkthrough with four localized, full-aspect product stills. Chapter links work without scripts. No autoplay or video request on page load. The optional MP4 link follows the stills.
- Keep the voluntary study inside the app. Show simulated figures as simulations.
- Use a warm reading surface for measurement. Use labeled bars with a shared zero, comparable scales within each chart, sample size, date, source and a plain-language limitation. Never equate a prediction error with relief.
- Check 320–1440px and 200% zoom, keyboard, no JavaScript, focus and reduced motion. Update all three route hashes and inspect images after the next production deployment cycle.
- Run node --test apps/landing/marketing/tests/*.test.mjs from repository root. Report pre-existing failures separately. Do not change a historical test to make a new design pass.

## Product and research, December 15 JST

A visitor can see four real screens by scrolling, go directly to a chapter, open the App Store or choose a walkthrough. Keep the hero centered with one blue action, open spacing and real Anicca artwork. No questionnaire, seven-day prompts, study recruitment or future release placeholders belong on the public home. Preserve dated reviews separately. Never infer relief from ratings or scenario accuracy.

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
