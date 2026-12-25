# Anicca design system

Every screen Anicca makes is designed with **[Astryx](https://github.com/meta/astryx)**, Meta's open-source design system (MIT, beta): the iPhone app, websites, web apps, browser extensions and games. This file says how, for each kind of screen. It replaces every earlier design rule in Anicca's repositories, including the token tables that used to be here.

- **Where Anicca's look lives:** `design/astryx/theme/anicca.mjs` (app, extension, games) and `design/astryx/theme/anicca-web.mjs` (aniccaai.com). Colors, text sizes, corners and spacing are defined there and nowhere else. To change the look, change the theme and run `npm run build` in `design/astryx`.
- **What it has to feel like:** a Buddhist company. See [A Buddhist company](#a-buddhist-company).
- **What stops a change that skips this:** `python3 design/astryx/gate.py`. See [The check](#the-check).

## A Buddhist company

Anicca is a Buddhist company, and people should see and feel that on every screen. The company rule is `RULE CORE-BUDDHIST-INTERVENTIONS`, at the top of [`team/RULES.md`](https://github.com/Daisuke134/anicca-ops/blob/main/team/RULES.md), and the brand plan is [`BUDDHIST-BRAND-PLAN.md`](https://github.com/Daisuke134/anicca-ops/blob/main/team/brand/BUDDHIST-BRAND-PLAN.md). The precepts themselves are written there, once. This section is what they mean for a screen.

**How it looks**

| Part | What | Why |
|---|---|---|
| The one thing to press | `accent`, the ochre of a forest monk's robe, with dark text | One robe-colored thing on a quiet page shows where to go. Don't use it for decoration. |
| Headings | `--anicca-color-heading`, the deep green of a forest monastery, in a serif face | Calm, and close to how the teachings are printed |
| Page | Cream paper, a lot of empty space, one idea per screen | Space is part of the practice |
| Mark | The ensō (円相), an open brush circle | It is already Anicca's logo in the app |
| A teaching | The words, then its source (text and number) and the translator, always visible | People can check it |
| Mascot | A friendly face at the door. It never stands in for a monk or the Buddha. | It is art, not the teaching |

Use words, the ensō, the lotus and our own brush writing. Never turn a Buddha image, his footprint or the Dhamma wheel into decoration, a button, a loading sign or a joke, and never put sacred words where feet go. Bright green is for the app icon and the mascot's scenery only. Use only pictures we made or have the right to use, and never a Shinto shrine: that is another religion.

**What a screen never does**

- **Hurry, frighten or shame anyone.** No countdowns, no "3 left", "last chance", red badges to pull people back, or "you'll lose your streak". Count days of practice if it helps, and say nothing when a day is missed.
- **Deceive.** No invented reviews, numbers, scarcity or discounts, no ad that looks like advice, no AI that passes for a monk or a person, and no "the Buddha said" without a source that was checked.
- **Make leaving hard.** Price, renewal date and how to cancel are on the same screen as the button that starts paying. "No thanks" is as easy to find as "yes" and never insults the person. Closing always works.
- **Feed craving.** No endless scroll, autoplay to the next thing, or random rewards. A finished practice ends, and the person can put the phone down.
- **Promise a cure.** Say what the practice is and what was measured.

The check below catches the plainest of these words. The person or agent who reviews the pull request looks for the rest, using this list.

Before and after, on real screens: [iPhone feedback screen](design/astryx/examples/iphone-feedback.jpg), [Anicca Aside panel](design/astryx/examples/aside-panel.jpg).

## Steps for any UI change

No packages or no Xcode where you work? For iPhone, `DesignSystem/AstryxParts.swift` is enough to start, and the pull request's own build proves it compiles. Say in the pull request what you couldn't run.

1. **Find the part.** `cd design/astryx && npm ci`, then `npx astryx search "<what the screen does>"`, `npx astryx build "<the page>"` (picks one of 58 page templates) and `npx astryx component <Name>`. This works for every kind of screen: on iPhone or in a game you read the anatomy, states and accessibility notes and draw them yourself.
2. **Read the one or two design rules that apply** in [`docs/design`](https://github.com/meta/astryx/tree/main/docs/design): color emphasis, control rhythm, spatial hierarchy, typography, user states, system states, non-text contrast, motion, reduced motion. For AI replies, thinking and tool use, read agentic states.
3. **Build it** the way the table below says for that kind of screen.
4. **Run the check:** `python3 design/astryx/gate.py`.
5. **Read it as the person would,** against [What a screen never does](#a-buddhist-company). If one line fits, change the screen.
6. **Look at it.** Put before and after pictures in the pull request, in light and dark, and name the Astryx parts and rules you used.

[Mobbin](https://mobbin.com) and other products are still good places to learn what a flow should do. The parts and values come from Astryx.

## How each kind of screen uses Astryx

| Screen | Where | Use |
|---|---|---|
| **New web app or website** | any repository | React 19 with Astryx components. See [React](#react). |
| **iPhone app** | `apps/mobile/anicca-ios` | `AstryxTokens` for values, `AstryxParts` for controls. See [iPhone app](#iphone-app). |
| **Web, no React** | `apps/landing/marketing`, `apps/anicca-aside`, `apps/oss-onboarding`, `runtime/dashboard`, pages under `public/` | The token file plus the component's anatomy. See [Web, no React](#web-no-react). |
| **aniccaai.com pages in Next.js** | `anicca-products/apps/landing` | React 18, so Astryx components can't run yet. Same as Web, no React. See [Moving aniccaai.com to components](#moving-aniccaaicom-to-components). |
| **Games** | `anicca-ops/games`, `anicca-ops/products` | See [Games](#games). |
| **Anything not listed** (Android, watch, TV) | | Add a row here, and the file type to `kinds_with_a_row` in `design/astryx/gate.json`. The check stops new Kotlin and Dart screens until then. |
| **Email** | | Copy the theme's values into the email, because mail apps don't read CSS variables. Not checked. |

Old screens are left alone until someone changes them. When you change one, the lines you write use Astryx. Rebuilding a whole old screen is a separate decision.

### React

Pin the versions in `design/astryx/package.json`. Astryx is in beta and can change between releases.

```sh
npm install @astryxdesign/core@0.7.35 @astryxdesign/theme-neutral@0.7.35 react@19.2.0 react-dom@19.2.0
npm install --save-dev @astryxdesign/cli@0.7.35
npx astryx template <name> src/App.tsx    # start from a template, not an empty page
```

Copy Anicca's theme from `design/astryx/dist/` into `src/astryx/`: `anicca.css`, `anicca.css.d.ts`, `anicca.js`, `anicca.d.ts` and `anicca.variants.d.ts`.

```tsx
import '@astryxdesign/core/reset.css';
import '@astryxdesign/core/astryx.css';
import './astryx/anicca.css';
import {Theme} from '@astryxdesign/core/theme';
import {aniccaTheme} from './astryx/anicca';
```

Wrap the app in `<Theme theme={aniccaTheme}>` (`aniccaWebTheme` for aniccaai.com). Use Astryx's `Button`, `TextInput`, `Dialog` and so on, never raw `<button>`, `<input>`, `<select>`, `<textarea>` or `<dialog>`. Run `npx astryx doctor` before the pull request.

### iPhone app

Astryx's own Swift package says "Nothing here is supported for production apps", so the app doesn't depend on it. The app uses Astryx's values, anatomy and rules instead, in SwiftUI.

| Need | Use | Astryx source |
|---|---|---|
| Any color, space, corner, duration, text style | `AstryxTokens` (generated from the theme, follows dark mode and the person's text size) | theme tokens |
| Button | `.buttonStyle(AstryxButtonStyle(variant: .primary))`, one primary per screen, then `.secondary`, `.ghost` | `Button` |
| Choosing one of several | `.buttonStyle(AstryxSelectableStyle(isSelected:))` | `SelectableCard`, `ToggleButton` |
| Text field | visible label above, then `.astryxField()` | `TextInput`, `TextArea`, `Field` |
| Card | `.astryxCard()` | `Card` |
| Sheet, alert, menu, tab bar, switch, date picker | Apple's own control, tinted with `AstryxTokens.color.textAccent` | `BottomSheet`, `AlertDialog`, `DropdownMenu`, `Switch` |
| Empty, loading, error | Same anatomy and wording rules, drawn with `AstryxTokens` | `EmptyState`, `Skeleton`, `Banner`, system states |
| Chat | Same anatomy, drawn with `AstryxTokens` | `Chat`, agentic states |
| Mascot, illustrations, Rive files | Anicca's own art. Record the reason. | |

Need a part that isn't in `DesignSystem/AstryxParts.swift`? Add it there, so the next screen can use it.

**Changing something old screens share.** `V13/Theme.swift`, `AppTheme.swift` and `ChunkyButtonStyle` are for old screens only, and new screens don't use them. To change how they look, keep the name and make it draw the Astryx value or part. Wrap a style as `PrimitiveButtonStyle` with `Button(configuration).buttonStyle(AstryxButtonStyle(…))`; calling its `makeBody` yourself loses the disabled and reduced-motion states. Then read every place that uses it, because the check sees only the lines you change, not the white label or spinner your new color made unreadable.

 Text on the accent is always `onAccent` (dark): white on it is 2.2:1, and small text needs 4.5:1.

Before every App Store submission:

1. **No cut-off text** in buttons in `en`, `ja`, `es`, `fr`, `de` and `pt-BR`. Labels wrap; a button never holds a paragraph.
2. **One language per session.** Every screen, reply and notification follows the person's language (`Locale.preferredLanguages`). Nobody outside Japanese ever sees Japanese.
3. **Proof.** Simulator screenshots in the main languages, light and dark, and a short screen recording of onboarding and chat.

### Web, no React

Link `design/astryx/dist/anicca.tokens.css` (or `anicca-web.tokens.css` for aniccaai.com). If the page ships as its own package, add a copy to `COPIES` in `design/astryx/build.mjs`. Then use `var(--color-…)`, `var(--spacing-…)`, `var(--radius-…)` and `var(--text-…)`, and draw each control the way `npx astryx component <Name>` describes: 44px touch height, visible focus, every state. `apps/anicca-aside/sidepanel.html` is a finished example.

The token file follows the visitor's dark mode. On an old page that is light only, add `html { color-scheme: light; }` after it until the whole page has moved. aniccaai.com pages also follow `apps/landing/marketing/DESIGN.md` for what a page says and how it is checked.

### Games

Astryx has nothing for the game world itself: scenes, characters, effects and 3D are the game's own art, with a recorded reason. Everything around it does use Astryx: menus, buttons, settings, score, text, pause, results and share cards. Take those from [Web, no React](#web-no-react), or [React](#react) if the game is a React app. Follow Astryx's reduced-motion rule for screen shake, flashes and camera moves, and never tell a player something by color alone.

## The check

```sh
python3 design/astryx/gate.py              # my branch and uncommitted work, against main
```

It reads only the lines a change adds. It stops the change when those lines:

- type a color, text size, corner or spacing by hand;
- add a screen or page that doesn't use Astryx at all;
- use a raw control in a React app that has Astryx, or start a React app without it;
- add a kind of screen that has no row above;
- use words that rush, frighten or shame people, such as "last chance", "only 3 left", "don't break your streak" or 期間限定, in a screen or in the iPhone app's text files.

When Astryx really has no answer, write why in the code. The check prints every reason, so reviewers see them:

```swift
// astryx-exception: the app icon has its own fixed green
// astryx-exception-file: hand-drawn leaf, the numbers are the drawing      (first 15 lines, whole file)
```

"No time" or "same as before" is not a reason. Its tests are in `design/astryx/test_gate.py`.

Where it runs by itself:

| Repository | When |
|---|---|
| `anicca` | Every pull request, inside `scripts/verify-agent-contract.sh`. Ones opened before the rule only get a notice. |
| `anicca-products` | Pull requests that touch the site, inside `.github/scripts/test_publish.py`. |
| `anicca-ops` | Every change from the worker loop, inside `team/scripts/agent_loop.py`, and before a push where the hooks are installed. |

It can't see everything: Tailwind's own step classes (`p-6`, `text-lg`), CSS values split over several lines, colors drawn on a canvas, screens built by Python, and pushy words in other phrasings or languages all pass. The rule still covers them, so reviewers look for these.

`npm run check` in `design/astryx` fails when a generated file no longer matches the theme, or when a text or border color is too faint to read (WCAG 2.2 AA, both themes, light and dark).

## Moving aniccaai.com to components

Not started. This is what it would take, so the decision can be made on its own.

- **Gain:** real Astryx components on 269 `.tsx` files, 29 of which build raw controls today; dark mode, focus and keyboard behavior that no one has to redo; one set of parts instead of shadcn plus hand-made ones.
- **Cost:** Astryx needs React 19 and the site runs React 18.3 on Next 14.2, so Next, React and the libraries that depend on them all move first. Astryx's stylesheet with the theme is 380 KB (60 KB compressed), which matters on pages people reach from search.
- **Suggested order:** upgrade Next and React with no visual change, then use components on signed-in or form pages, and leave static article pages on the token file.

## Research and model posts on aniccaai.com

1. Open with the finding in one sentence and one clear picture.
2. Show the same situation with and without the intervention, side by side.
3. Publish honest comparisons against base models and outside benchmarks, with failures, speed, cost, and real and simulated sample counts kept apart.
4. End with a three-step quickstart the reader can copy.
