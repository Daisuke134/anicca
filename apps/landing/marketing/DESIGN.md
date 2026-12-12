---
version: alpha
name: Anicca-Muse-design-analysis
reference_catalog: https://github.com/VoltAgent/awesome-design-md
reference_systems:
  - meta (VoltAgent/awesome-design-md/design-md/meta/DESIGN.md)
  - apple (VoltAgent/awesome-design-md/design-md/apple/DESIGN.md)
  - muse.ai (live CSS audit 2026-12-12)
description: >
  Anicca's public marketing design system follows the VoltAgent/awesome-design-md
  specification, fusing Meta's Optimistic monochrome product clarity (muse.ai) with
  Apple's gallery-first restraint. A stark #FCFCFC canvas alternates with a pure
  #111112 obsidian cinema video stage. UI chrome is strictly monochrome (#000000
  primary pill CTAs, #F5F5F7 neutral cards, #E9EAEB borders) with a single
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
  ink-button: "#000000"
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

## Overview
Anicca's landing pages (`/`, `/en`, `/ja`) adopt the **VoltAgent/awesome-design-md** specification, benchmarked directly against `https://muse.ai` (Meta) and `apple.com`. The page reads like a calm, high-contrast museum gallery: pure white/off-white canvas (`#FCFCFC`), crisp black typography (`#111112`), generous breathing room, and a single dark obsidian video cinema stage (`#111112`) that lets real iOS product walkthroughs speak without decorative noise.

## Colors
- **Light Canvas & Surfaces**: `#FCFCFC` page background (flat, no radial color washes), `#FFFFFF` elevated cards, `#F5F5F7` bento cards, `#E9EAEB` hover surface.
- **Dark Cinema Stage**: `#111112` stage container, `#1A1A1D` video tiles, `rgba(255,255,255,0.12)` subtle borders, `#FFFFFF` active chapter pill & active card ring.
- **Typography Ink**: `#111112` primary ink, `#5D6C7B` muted secondary copy, `rgba(247,248,250,0.70)` dark-stage secondary copy.
- **Interactive Accent**: `#0064E0` on light surfaces and `#4B93FF` on dark surfaces — used strictly for inline links, focus outlines, and subtle status cues. **Never** use green/neon card borders, green background glows, or green pill fills.

## Typography
- System geometric sans (`SF Pro Display` / `Inter` / `Hiragino Sans` / `Noto Sans JP`) with tight negative tracking (`-0.045em` display, `-0.04em` section headings).
- Japanese pages (`html:lang(ja)`) use `word-break: auto-phrase` and slightly taller line-height (`1.22`) without fixed narrow character traps.

## Layout
- Single centered container `min(100% - 40px, 1120px)`.
- Vertical rhythm: Sticky frosted glass header (`68px`) → Centered Rebus Hero → Obsidian 4-Up Cinema Stage (`9:16` native MP4 walkthroughs) → 2-Column Neutral Bento Grid → 3-Column Editorial Cards → Collapsible Values → Monochrome Closing CTA & Minimal Footer.

## Elevation & Depth
- Light chrome stays flat with `1px solid rgba(0,0,0,0.09)` hairlines; shadows appear only on primary CTAs (`0 10px 26px rgba(0,0,0,0.14)`), editorial card hover (`0 16px 42px rgba(0,0,0,0.07)`), and the dark cinema stage (`0 32px 84px rgba(0,0,0,0.22)`).

## Shapes
- Buttons & pills: `999px` full pill radius (`min-height: 54px` primary CTA, `44px` touch floor on nav/chapters).
- Stage & closing CTA container: `32px` radius (`--radius-2xl`).
- Bento & editorial cards: `24px` radius (`--radius-xl`).
- Video cards & device frames: `22px` / `18px` radius.

## Components
1. **Muse Rebus Hero (`.landing-rebus-headline`)**: Inline circular `.mascot` avatar (`1.12em`, neutral `#F5F5F7` circle with `rgba(0,0,0,0.10)` hairline, spring hover) + staggered word-by-word rotating phrase (`.landing-rebus-phrase` / `.rebus-word`).
2. **Primary & Secondary Pill CTAs**: `#000000` solid pill (`.store`) paired with `#FFFFFF` hairlined secondary pill (`.btn-ghost`).
3. **Obsidian Cinema Walkthrough Stage (`.ux-showcase`)**: 4 interactive `.chapter-btn` pills (`aria-pressed="true"` renders pure `#FFFFFF` pill with `#111112` ink) synced to 4 same-origin H.264 MP4s (`-en.mp4` on `/en`, `-ja.mp4` on `/ja`).
4. **Neutral Bento Grid & Editorial Row**: `#F5F5F7` monochrome cards with uppercase `#5D6C7B` kickers.

## Do's and Don'ts
- **Do**: Keep all chrome monochrome (`#FCFCFC`, `#F5F5F7`, `#111112`, `#000000`); animate only GPU-composited `transform` and `opacity`; verify `/en` serves only `-en.mp4` and `/ja` serves only `-ja.mp4`; honor `prefers-reduced-motion: reduce`.
- **Don't**: Never add green/neon background washes, green borders (`#1F9D58`, `#6EE7A0`, `#86EFAC`, `#DDF2E4`, `#F4FCF6`), upward/external arrow glyphs, or GitHub Release MP4 URLs.

## Responsive Behavior
- `<= 960px`: 4-column video grid collapses to 2 columns; 3-column editorial row stacks to 1 column.
- `<= 680px`: 2-column bento grid and video grid stack to 1 column; secondary nav links collapse cleanly while keeping locale switcher accessible.

## Iteration Guide
- Every visual update must (1) update `pages/en.html` and `pages/ja.html`, (2) recompute SHA-256 digests in `route-manifest.json`, (3) pass all landing contract tests (`node --test`), and (4) be visually verified via rendered screenshots before merging.

## Known Gaps
- `Optimistic VF` custom webfont is proprietary to Meta; system `SF Pro Display` / `Inter` / `Hiragino Sans` provides the closest zero-latency geometric substitute.
