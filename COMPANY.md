# Anicca — Single Source of Truth (`COMPANY.md`)

**Canonical Location**: `Daisuke134/anicca/COMPANY.md` (Monorepo Root)
**Last Updated**: `2026-12-15`
**Scope**: THE ONE AND ONLY canonical company profile, pitch narrative, verified metrics, and Q&A reference for ALL agents (`Instinct`, `Claude`, `Gemini`, `Codex`, `ChatGPT`, `Dots`, `Pally`, `Fo`, `Pickle`, `Boba`, `Muse`, `Grokbot`) and ALL external applications, investor decks, and outreach.

**Mandatory Agent Rules**:
- **ONE Company MD (Monorepo Root)**: `Daisuke134/anicca/COMPANY.md` is the single source of truth. All legacy pitch/Q&A files in `anicca-ops/team/applications/` (`COMPANY-PITCH.md`, `CANONICAL-ANSWERS.md`, `CANONICAL-PITCH-QA-2026-12-12.md`, `COMPANY-MASTER-10-CHAPTERS.md`, `PITCH-MASTER-2026-12-11.md`, `PITCH-CANONICAL-2026-12-14.md`) are **DEPRECATED — DO NOT READ FOR SUBMISSIONS**.
- **ONE Pitch Deck (ONE FILE IN GITHUB — LOCKED)**: `Daisuke134/anicca/pitch/ANICCA-PITCH-DECK.pptx` (12 slides — Official 10 Chapters / 10C Storyselling, real founder proof photos + latest iOS screens + verified App Store reviews, zero Cemetery, zero dissing). Do NOT create or use any other pitch deck file.
- **ONE Contact Email**: `keiodaisuke@gmail.com` (NEVER use `anicca-agent@inkboxmail.com` on any application form).
- **ZERO Dissing Any Company**: NEVER criticize or speak negatively about Minchalle, Headspace, Calm, Finch, Muse, Mendi, Replika, or any other company or modality.
- **Location Policy**: Location is NOT a constraint — relocating to San Francisco / global expansion.
- **Mandatory Attribution**: Every external submission MUST log `actor_agent` (exact agent name or `human:daisuke`) and `contact_email` in `anicca-ops/brain/applications/pipeline.md` (never `?`).
- **Master Architecture Spec**: `docs/superpowers/specs/2026-12-10-anicca-7pillar-architecture-and-roadmap.md`
- **Unified Benchmark Spec**: `docs/superpowers/specs/2026-12-15-public-benchmarks-all-models-aggregate.md`

## 1. What Anicca Is & What We Solve

- **One-Line Mission / Hook**: **We simulate behavior to end suffering.** (Long-term mission: simulate the behavior of every living being to end suffering. Product focus today: suffering is obsession — we break obsessive loops in real time.)
- **Core Philosophy**:
  > Suffering is obsession. People hold on to things that change. Everything changes. Holding on is the pain. Anicca means everything changes. We are a Buddhist company. Our work is to help people let go.
- **Website / Open Ledger / App Store / Model**:
  - Website: https://aniccaai.com
  - Public Open Ledger: https://aniccaai.com/open/
  - Flagship iOS App: https://apps.apple.com/app/id6755129214
  - Open-Weight Model (`Manager v0`): https://huggingface.co/anicca-agent/manager-v0
  - Founder Proof Assets: `anicca-ops/assets/founder-proof/` (6 real photos/video)

## 2. Founder Story & Why Us (10 Years of Lived Research)

- **Founder & CEO**: **Daisuke Narita** (`keiodaisuke@gmail.com`)
- **Origin (Age 14)**: High-school entrance exam stress triggered severe OCD — repetitive compulsions (walking back and forth 4 times) and hair-pulling (trichotillomania).
- **Turning Point**: Discovered Buddhism's core insight — **suffering is obsession** (holding on to what inevitably changes, *Anicca*).
- **Engineering & Research Pedigree**: NAIST Master's (built a **mind-wandering detection system using eye-pupil and 1-channel brainwave sensors**) → MUFG Production AI Engineer (shipped Salesforce Agentforce to production & built quality evaluations) → built and shipped the live **Anicca iOS intervention app** solo with 24/7 AI agents.
- **10-Year Hands-On Exploration — 3 Core Proof Pillars (Matches Slide 11; Respectful Framing Only)**:
  1. **Brain Sensors & NAIST Master's Research** — built a mind-wandering detection system using **eye-pupil data and a 1-channel brainwave sensor** at NAIST, alongside daily self-testing with **Mendi & Muse brain-activity headbands** (`mendi_fnirs_headband.jpg`, `muse_eeg_headband.jpg`), plus Vipassana meditation and peer habit communities (e.g., Minchalle).
  2. **Self-Tested Brain Ultrasound (Unified Effort)** — personally underwent **MRI-guided focused brain ultrasound** at **ISC Santa Monica**, using MRI imaging to target deep brain tissue at `0.7 mm` precision (`tfus_isc_santa_monica_front.png` + `mri_neuronavigation_l_caud_0_7mm.png`).
  3. **Ultrasound Hardware Prototype** — built a **custom focused-ultrasound hardware prototype** at **EverFocus Lab** (`everfocus_ultrasonic_levitation_prototype.mp4`).
  - **Why Anicca Now**: Bringing a decade of firsthand obsession-relief work into an open-weight behavioral simulation model (`Manager`) and multi-channel intervention platform accessible to anyone at 3 a.m. on the devices they already carry.

## 3. Three Core Product Pillars

1. **Pillar 1 — The Model (`Manager`: Open-Weight Behavior & Simulation Model)**
   - Simulates how a specific human will respond to candidate interventions (including staying silent / `pass`) *before* acting, then selects the intervention most likely to help them let go of an obsessive loop.
   - **Honest Stage Disclosure**: The live iOS app currently runs base `DeepSeek V4.1 Flash`; wiring `Manager` closed-loop simulation + ontology + multi-channel action selection into production is active engineering priority #1.
2. **Pillar 2 — The Eval (`BehaviorBench`: Open Unified Benchmark for Behavior & Simulation Models)**
   - **Layer 1 (5 Intervention Categories)**: (1) Humor / Perspective Shift (e.g., Oogiri-Bench), (2) Voice / Acoustic Comfort, (3) Conversational / Psychological Intervention, (4) Visual / Ambient / UI Intervention, (5) Habit / Behavioral Nudge.
   - **Layer 2 (Sim-to-Real Optimal Intervention Selection)**: Compares `Manager`, `EmPerson`, `OSim`, `Ampersand`, `MIMESIS`, `UserLM`, and frontier LLMs on whether the intervention a model *simulates and picks as best* actually performs best in real-world human outcomes.
3. **Pillar 3 — Interventions Everywhere (Multi-Channel Delivery)**
   - Expanding beyond a single in-app chat screen to iOS Live Activities / Lock Screen / notifications, desktop & browser extensions (`Anicca Aside`), voice/messaging (LINE/SMS/Slack/Calendar), broadcast/social (YouTube Live), wearables, and an open `Manager` API/SDK on Vercel AI Gateway for any AI agent interacting with humans.

## 4. Verified Metrics Only (`brain/numbers/pitch-snapshot.md`, 2026-12-15)

- **App Store Rating**: **4.53★** across **49 verified ratings**
- **Daily Active Users (PostHog Baseline 2026-10-26)**: **3.2 avg DAU (30d)** / **5 active last 24h** (replaces MAU-led pitch framing; 67,761 organic views in 7d across 18 platforms, 6,274 total followers)
- **Verified 5★ App Store Reviews (`id6755129214`)**: `vivi3792` (*“This is the app I was looking for! It gently stays by your side, and it really calms me down.”*) · `agk925&` (*“It doesn't just send notifications — it actually guides you to take action. So good!”*)
- **Paid Ad Spend**: **$0** (100% organic)
- **Paying Subscribers / MRR**: **6 active paying subscribers** / **$16.47 MRR** (public open ledger at `https://aniccaai.com/open/` shows **$12.34 MRR** / 4 subs — cite exact source)
- **Organic Social**: **4,142 TikTok followers**
- **Programs & Credits**: Selected **JETRO J-StarX Global Bootcamp in Kyushu**; Accepted **Langfuse Startup Program ($2,000 Cloud credits)**; **White Circle Halo (HF credits)**; **Future AGI for Startups ($6,000 credits, card-blocked)**.
- **NEVER QUOTE**: Do NOT quote historical `$2,188` cumulative revenue or unverified download counts.

## 5. Standard Application Q&A (Canonical Answers)

- **What does your company do? (50 chars)**: We simulate behavior to end suffering.
- **Describe your product in 2 sentences**: Anicca builds Manager, an open-weight behavioral simulation model that simulates how a specific person will respond to candidate interventions before acting, helping them let go of obsessive loops in real time. We pair Manager with BehaviorBench (an open Sim-to-Real intervention benchmark) and multi-channel consumer & API interventions.
- **Current stage / funding**: **Incorporated solo company** (100% founder-owned, self-funded ~$1K personal spend; no external institutional funding raised yet; relocating to San Francisco and ready for US Delaware C-Corp structure for US investors/accelerators).
- **Business model**: Consumer iOS subscription live today ($59.99/yr, $0 ad spend) → **Decision-Making & Intervention Simulation API** for enterprises (digital marketing & product launches), governments (election & policy forecasting), and AI agent teams to simulate strategies and interventions end-to-end before acting.
- **Trillion-Dollar Path (SOM → SAM → TAM)**: SOM `$6M ARR` (`100K` organic US/JP iOS subscribers × `$59.99/yr`) → SAM `$600M/yr` (`~1%` of WHO's `970M` mental-disorder population × `$59.99/yr` + B2B pilots) → TAM `$1T+` Human Behavior World Model layer predicting how `8B` humans react beneath every consumer, enterprise, and robotics AI.
- **Why now?**: Frontier LLMs can generate text, but AI agents still fail at predicting real human behavioral responses; open behavioral simulation models + Sim-to-Real evals are the missing infrastructure layer for every consumer, enterprise, and government agent.

## 6. Live Website Alignment (`https://aniccaai.com/`, synced 2026-12-15)

- **Identity**: **Anicca — the Simulation and Intervention Company.** ("The mascot is the face; Manager is the mind.")
- **Core Product Copy**: *"The 3am rumination. The loop you cannot stop. Anicca is the mascot who talks with you. Behind it, Manager simulates how people respond before acting — then delivers the one intervention that helps: a word, a joke, or silence."*
- **Surfaces (One intelligence, every surface)**:
  - **Live**: iOS (flagship intervention app: 3-minute quests, streaks/XP, living mascot), Socials (pre-simulated daily posts), Livestreams (YouTube Live mascot), Client work.
  - **In Development**: Chrome (`Anicca Aside`), Android, Enterprise (behavior simulation & intervention).
- **Unified Population Twin & Open Benchmarks**:
  - **270-person roster / 5,000-person population** for pre-intervention simulation & preregistration.
  - **Behavior Prediction Error (lower is better; 0.00 = perfect, 0.50 = coin flip)**: Grok `0.355`, GPT `0.356`, `Manager v1` `0.383` (calibrating — radically honest).
  - **Intervention Simulation**: `Preregistered 14`, `Resolved 0` (closing outcome resolution is #1 engineering priority).
  - **Society Simulation**: `Fully connected 0/30`, `Twin population 5,000`.
- **Scope Guardrail**: **Physical AI Cemetery is NOT part of the core Anicca pitch or product pillars** — exclude from all decks and accelerator applications.
