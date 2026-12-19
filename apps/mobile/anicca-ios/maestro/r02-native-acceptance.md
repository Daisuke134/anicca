# R-02 native acceptance without a release

Generate the 18 deterministic flows for the exact candidate’s normal Welcome →
AI consent path (never the diagnostic intake), from `apps/mobile/anicca-ios`:

```sh
python3 scripts/capture_r02_native_acceptance.py /tmp/r02-flows
maestro check-syntax /tmp/r02-flows/*.yaml
```

Do not point the earlier 50474118564 job at an old build or present its frames as
new. Install an unsigned native simulator build of the new integrated candidate
on a disposable hosted macOS runner. Keep exact app SHA, harness SHA, Xcode,
simulator model/runtime, locale and each flow verdict together. Do not patch
product source while building it for capture.

1. `<locale>-ui.yaml` starts fresh and waits for AI consent without entering a
   goal or selecting a plan. It requires exactly the four localized dock labels,
   mascot header, one top-right phone path, interview exit, Future without
   required manual routine/goal, and chat composer submission with no tier
   chooser. It emits seven real-app PNGs per locale (four tabs, active
   interview, voice disclosure, chat submission). Only use a simulator with
   Manager routed to an isolated endpoint (or loopback with production fallback
   separately blocked), synthetic sample account state, and no real user data.
   Showing the submitted message in chat is not proof of a remote reply.
2. `<locale>-voice-state.yaml` reuses the already onboarded simulator and
   validates first-use disclosure and the explicit transition into listening.
   Only enable the simulator's mic/speech permissions on a runner without
   external audio feed or access to real user data. A simulator without Speech
   Recognition can fail; preserve that failure without marking physical
   dictation, audio quality, latency, or interruption as passed.
3. `<locale>-plans-view.yaml` runs **separately** using the same source with the
   already authorized sandbox/storefront configuration. It verifies actual
   annual and monthly cards, billing amount, close and the visible restore
   affordance. It never clicks purchase confirmation, plan checkout or Restore.
   An unavailable catalog is a blocker. Do not inject products or generated
   screens to make it green.

The legacy GB-309 production inference workflow intentionally has a different
scope and must not substitute for these checks or be dispatched together with
this isolated capture. No TestFlight upload or App Store submission is part of
this harness. Distinguish source checks, completed native steps, failed native
steps, and actual screenshots. A screenshot or a compiler pass is not a
full-locale translation audit or live-backend receipt.


Template `r02-native-capture-workflow.template.yml` is inactive under `maestro/`.
For one approved exact candidate, substitute `@APP_SHA@` and a fresh dedicated
`@QA_BRANCH@`, then place the rendered file in that isolated ref's
`.github/workflows/`. Do not merge the workflow into product main. The first
artifact is Japanese screens only, before listening state or the other locales.
An artifact may be partial; require both the per-stage PNGs and `cases.tsv`.
No real purchase/restore or production-backed plan job is started by it.
