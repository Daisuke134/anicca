# Anicca Homepage Design & Motion System (`DESIGN.md`)

Scope: `/` and `/en` serve the English homepage; `/ja` serves the Japanese homepage. Anicca provides timely proactive support across everyday surfaces (starting on iOS via App Store ID `6755129214`). Keep every product claim grounded in shipped behavior and real captures; never represent research or unreleased features as shipped app behavior.

## Reference Benchmark Contract (Value #2: Learn From the Past)

| Reference | Pattern Applied (Close Difference to Zero) | Guardrail |
| --- | --- | --- |
| [Meta Muse (`muse.ai`)](https://muse.ai/) | Luminous `#FCFCFC` editorial canvas, crisp geometric sans-serif display type, **inline rebus hero lockup** (`Anicca [mascot], ...` + word-by-word staggered rotating phrase), **dark cinema walkthrough stage** (`#0D0E12`) with synchronized chapter switcher, airy `#F4F5F7` bento cards, 3-card editorial row, high-contrast `#0F1115` pill CTAs | Zero Meta/Muse assets; 100% Anicca mascot, real iOS 1.12.4 captures, and truthful claims |
| Motion Engineering (`emilkowalski` / `ui-craft` / `frontend-design`) | GPU-composited animation ONLY (`transform`, `opacity` — never layout properties), spring deceleration curve `cubic-bezier(0.22, 1, 0.36, 1)`, orchestrated page-load stagger (`80ms`), `IntersectionObserver` scroll reveal, tactile active press (`scale(0.975)`), full `prefers-reduced-motion:reduce` parity | Zero decorative slop motion; every animation maps to state, hierarchy, or affordance |

## Visual & Motion Tokens

- **Canvas & Surfaces:** `--bg: #FCFCFC`, `--surface: #FFFFFF`, `--card: #F4F5F7`, `--stage: #0D0E12`, `--stage-card: #161820`
- **Ink & Accent:** `--ink: #0F1115`, `--muted: #5B616E`, `--accent: #1F9D58` (emerald live pulse & active ring)
- **Motion Curves:** `--ease-out-expo: cubic-bezier(0.22, 1, 0.36, 1)`, `--ease-spring: cubic-bezier(0.34, 1.56, 0.64, 1)`
- **Interactive Targets:** Minimum `44px` nav/footer targets, `54px` primary App Store pill CTA, visible `:focus-visible` ring (`3px solid #1F9D58`), zero horizontal overflow down to `320px`.

## Media & Locale Parity Gate (Mandatory Before Publish)

1. **Same-Origin Native MP4 Only:** Never embed GitHub Release download URLs (`application/octet-stream` + `attachment`). Host H.264 Main (`yuv420p`, `+faststart`) MP4s + JPEG posters directly under `apps/landing/public/videos/` with `Content-Type: video/mp4` and `Accept-Ranges: bytes`.
2. **Strict Locale Video Parity:** `/en` MUST reference ONLY `-en.mp4` / `-en.jpg` (visually verified 100% English frames); `/ja` MUST reference ONLY `-ja.mp4` / `-ja.jpg`.
3. **Contract Preservation:** Keep 1 `<h1>`, 2 `class="store"` Apple App Store CTAs (`id6755129214`, `ct=home_{locale}`), `/blog` in primary nav, `/blog/manager` + `#research`, verbatim approved `#values`, canonical/hreflang, and `route-manifest.json` SHA-256 parity.
