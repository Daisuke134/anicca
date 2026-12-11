---
spec: "https://github.com/google-labs-code/design.md"
brand: "Anicca"
surfaces:
  - "web:aniccaai.com"
  - "ios:Anicca (V13)"
  - "research-blog:aniccaai.com/blog"
references:
  mobbin_mcp: "https://mobbin.com (Duolingo iOS animations & tactile buttons, Finch onboarding)"
  designmd_registry: "https://designmd.co"
  research_editorial: "https://ampersand.humansand.ai/blog/ (interactive replay, honest ablations, clean tables)"
tokens:
  color:
    canvas_cream: "#FEF9F1"
    ink_primary: "#1F212B"
    ink_muted: "#8C8F99"
    brand_forest: "#1B3B2B"
    action_green_bright: "#58CC02"
    action_green_edge: "#58A700"
    action_green_deep: "#2E9E61"
    accent_coral: "#F2734D"
    accent_gold: "#C8A44D"
    surface_border: "#E6E6E6"
  typography:
    web_editorial_display: "Georgia, 'Newsreader', serif"
    web_ui_sans: "Inter, -apple-system, BlinkMacSystemFont, sans-serif"
    ios_display: "SF Pro Rounded"
    ios_body: "SF Pro Text"
  motion:
    mascot_idle: "subtle breathing + periodic blink (reduce-motion safe)"
    mascot_hop: "spring(bounce: 0.3) with volume-preserving squash & stretch"
    tactile_button_press: "3pt bottom edge depression on press"
---

# Anicca Design System (`DESIGN.md`)

All AI coding agents (`@codex`, `@command-code`, `@opencode`, Claude, Gemini) MUST read this file and consult **Mobbin MCP** (real production UI patterns such as Duolingo and Finch) before creating or editing any Web (`aniccaai.com`) or iOS (`apps/mobile/`) interface.

## 1. Unified Brand Architecture (`aniccaai.com` Single Origin)
- **`aniccaai.com` is the single canonical domain** for company positioning, iOS apps, open-weight models, and empirical research blogs. Do not fragment SEO authority across separate marketing domains.
- **Visual Mood**: Warm cream editorial (`#FEF9F1`) with deep forest serif headlines (`#1B3B2B`) on web, paired with tactile, warm, Duolingo-inspired interactive controls (`#58CC02` with `#58A700` 3pt tactile edge) and state-driven mascot motion (`MascotView.swift`) inside the iOS app.

## 2. iOS UI/UX & Localization Guardrails (Mandatory Pre-Submit Gate)
1. **Zero Button Text Overflow**: Primary green tactile buttons MUST have generous horizontal padding, `minimumScaleFactor` / clean line wrapping, and concise localized labels across all supported languages (`en`, `ja`, `es`, `fr`, `de`, `pt-BR`). Never pack dense multi-sentence prose inside a CTA button.
2. **Strict Multi-Language Parity & Reply Language Lock**: Every V13 screen and backend LLM/nudge request MUST respect the user's active device/app locale (`Locale.preferredLanguages`, not a hardcoded `ja`/`en` binary). An English, French, Spanish, German, or Portuguese user must NEVER receive a Japanese response.
3. **Visual Proof Before App Store Submit**: Every release candidate MUST produce Simulator screenshots across key locales plus a short screen-recording video demonstrating animations (breathing, blink, hop) and core chat/onboarding flows before App Store submission.

## 3. Research & Model Release Blog Standard (Ampersand-Inspired)
When publishing model releases, benchmark results, or open-source launches on `aniccaai.com/blog`:
1. Open with a single-sentence thesis + clean interactive/visual hero.
2. Show concrete **With vs. Without** simulated intervention transcripts side by side.
3. Publish honest ablations against base models and external benchmarks (explicitly stating failure modes, latency/cost trade-offs, and synthetic vs. real sample counts).
4. Include a copy-pasteable 3-step quickstart (`send_message` / `pass` / `AniccaWorld.step()`).
