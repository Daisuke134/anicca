# Anicca — Single Source of Truth (`COMPANY.md`)

**Canonical Location**: `Daisuke134/anicca/COMPANY.md` (Monorepo Root)
**Last Updated**: `2026-12-15`
**Scope**: THE ONE AND ONLY canonical company profile, pitch narrative, verified metrics, roadmap, and Q&A reference for ALL agents (`Instinct`, `Claude`, `Gemini`, `Codex`, `ChatGPT`, `Dots`, `Pally`, `Fo`, `Pickle`, `Boba`, `Muse`, `Grokbot`) and ALL external applications, investor decks, and outreach.

**Mandatory Agent Rules**:
- **ONE Company MD (Monorepo Root)**: `Daisuke134/anicca/COMPANY.md` is the single source of truth. All legacy pitch/Q&A files in `anicca-ops/team/applications/` (`COMPANY-PITCH.md`, `CANONICAL-ANSWERS.md`, `CANONICAL-PITCH-QA-2026-12-12.md`, `COMPANY-MASTER-10-CHAPTERS.md`, `PITCH-MASTER-2026-12-11.md`, `PITCH-CANONICAL-2026-12-14.md`) are **DEPRECATED — DO NOT READ FOR SUBMISSIONS**.
- **Canonical Pitch Decks (LOCKED)**:
  - **English (Global / US Investors)**: `Daisuke134/anicca/pitch/ANICCA-PITCH-DECK.pptx` (12 slides — Official 10 Chapters / 10C Storyselling, zero jargon, real founder proof photos + latest iOS screens + verified App Store reviews).
  - **Japanese (Japan Investors)**: `Daisuke134/anicca/pitch/ANICCA-PITCH-DECK-JA.pptx` (12 slides — identical 10C structure & Warm Stone/Terracotta design localized into natural Japanese).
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
- **Origin (Age 14)**: High-school entrance exam stress triggered severe OCD — repetitive compulsions (walking back and forth 4 times) and hair-pulling.
- **Turning Point**: Discovered Buddhism's core insight — **suffering is obsession** (holding on to what inevitably changes, *Anicca*).
- **Engineering & Research Pedigree**: NAIST Master's (built a **mind-wandering detection system using eye-pupil and 1-channel brainwave sensors**) → MUFG Production AI Engineer (shipped Salesforce Agentforce to production & built quality evaluations) → built and shipped the live **Anicca iOS intervention app** solo with 24/7 AI agents.
- **10-Year Hands-On Exploration — 3 Core Proof Pillars (Matches Slide 11; Respectful Framing Only)**:
  1. **Brain Sensors & NAIST Master's Research** — built a mind-wandering detection system using **eye-pupil data and a 1-channel brainwave sensor** at NAIST, alongside daily self-testing with **Mendi & Muse brain-activity headbands** (`mendi_fnirs_headband.jpg`, `muse_eeg_headband.jpg`), plus Vipassana meditation and peer habit communities (e.g., Minchalle).
  2. **Self-Tested Brain Ultrasound (Unified Effort)** — personally underwent **MRI-guided focused brain ultrasound** at **ISC Santa Monica**, using MRI imaging to target deep brain tissue at `0.7 mm` precision (`tfus_isc_santa_monica_front.png` + `mri_neuronavigation_l_caud_0_7mm.png`).
  3. **Ultrasound Hardware Prototype** — built a **custom focused-ultrasound hardware prototype** at **EverFocus Lab** (`everfocus_ultrasonic_levitation_prototype.mp4`).
- **Why Anicca Now**: Bringing a decade of firsthand obsession-relief work into an open-weight behavioral simulation model (`Manager`) and multi-channel intervention platform accessible to anyone at 3 a.m. on the devices they already carry.

## 3. Product Pillars & Phone-First AI Engineering

1. **Pillar 1 — The Model (`Manager`: Post-Trained Behavior Simulation Model)**
   - Simulates how a specific person or population will respond to candidate actions (a short phrase, a joke, a nudge, a strategy, or silence) *before* acting, then selects the intervention most likely to succeed.
   - **Post-Training Results (Measured, Zero PII)**: `Manager v3` (QLoRA on `Qwen3-8B`) cut real-outcome prediction error by **21.9%** vs base (`0.5335` vs `0.6828` MAE; Spearman `0.6606`, `0` unparseable outputs on the shared 93-post dev split). Open-weight `Manager v0` (135M) beat its base model on **20/20** SimBenchPop datasets (`+31.2` points).
   - **Honest Stage Disclosure**: The live iOS app currently runs base `DeepSeek V4.1 Flash`; wiring `Manager` closed-loop simulation + outcome logging into production is active engineering priority #1.
2. **Pillar 2 — The Eval (`BehaviorBench` + `verify.sh` Deterministic Gates)**
   - **Public Sim-to-Real Scoreboard**: Compares `Manager` against frontier models at `aniccaai.com/open` by logging predictions *before* acting and scoring real-world human outcomes.
   - **71/71 Automated CI Gates**: Every hourly flywheel cycle and Draft PR passes `sh scripts/verify.sh` (`COMPANY.md` SSOT check + 26 Promptfoo eval tests + 45 `models/manager/` unit tests). Synthetic data is strictly blocked from real-outcome calibration (`verdict: insufficient` when real labels = 0).
3. **Pillar 3 — Consumer Relief & Decision-Making Simulation API**
   - **Consumer Today**: Flagship Anicca iOS app (3-minute quests, living mascot, streaks/XP) + pre-simulated daily social videos + YouTube Live mascot streams.
   - **Enterprise, Government & AI Agents**: End-to-end **Decision-Making & Intervention Simulation API** allowing digital marketing teams (campaigns & launches), governments (election & policy forecasting), and autonomous AI agents to simulate how real humans will react *before* shipping or acting.
4. **Phone-First Autonomous Engineering (`Superpowers` + 24/7 Agent Fleet)**
   - Solo engineer directs full-stack ML, QLoRA post-training, spec-driven TDD (`docs/superpowers/specs/`), and Draft PRs straight from one phone with zero laptop IDE bottleneck and zero direct pushes to `main`.

## 4. Verified Metrics Only (`brain/numbers/pitch-snapshot.md`, 2026-12-15)

- **App Store Rating**: **4.53★** across **49 verified ratings** (flagship Anicca iOS app)
- **Daily Active Users (PostHog Baseline 2026-10-26)**: **3.2 avg DAU (30d)** / **5 active last 24h** (`67,761` organic views in 7d across 18 platforms, `6,274` total followers)
- **Verified 5★ App Store Reviews (`id6755129214`)**: `vivi3792` (*“This is the app I was looking for! It gently stays by your side, and it really calms me down.”*) · `agk925&` (*“It doesn't just send notifications — it actually guides you to take action. So good!”*)
- **Paid Ad Spend**: **$0** (100% organic)
- **Paying Subscribers / MRR**: **6 active paying subscribers** / **$16.47 MRR** (public open ledger at `https://aniccaai.com/open/` shows **$12.34 MRR** / 4 subs — cite exact source)
- **Organic Social**: **4,142 TikTok followers**
- **Programs & Credits**: Selected **JETRO J-StarX Global Bootcamp in Kyushu**; Accepted **Langfuse Startup Program ($2,000 Cloud credits)**; **White Circle Halo (HF credits)**; **Future AGI for Startups ($6,000 credits, card-blocked)**.
- **NEVER QUOTE**: Do NOT quote historical `$2,188` cumulative revenue or unverified download counts.

## 5. Roadmap & Simulation-Powered Milestones (Dec 2026 → 3 Months → 6 Months)

Every growth and product milestone is powered by Anicca's own simulation engine — simulating hooks, onboarding flows, pricing/interventions, and B2B strategies *before* execution:

- **December 2026 (This Month — Foundation & Closed-Loop Wiring)**:
  - Wire `Manager` simulate-first action selection and consented real-outcome logging into the live Anicca iOS app (move from `0` resolved outcomes to live daily outcome receipts).
  - Pre-simulate daily short-form video hooks & App Store onboarding on our 5,000-profile population to push organic conversion beyond `6` paying subscribers while maintaining `$0` ad spend.
  - Run `Manager v3+` on untouched public benchmarks (`BehaviorBench`, `SimBench`, `Twin-2K-500`) to unlock `release_eligible: true`.
- **3 Months (March 2027 — US Launch & Sim-to-Real Proof)**:
  - Relocate to San Francisco and incorporate US Delaware C-Corp structure alongside top US accelerator / investor outreach.
  - Scale flagship iOS app to **250+ paying subscribers** (`~$15K+ ARR` run rate) and **2,500+ consented real-world outcome logs**, demonstrating measurable improvement over frontier models on `aniccaai.com/open`.
  - Launch **2–3 live Decision-Simulation API design partners** (digital marketing & AI agent teams simulating campaign/agent decisions end-to-end).
- **6 Months (June 2027 — Scale Consumer Relief & Enterprise Decision API)**:
  - **1,000+ paying iOS subscribers** (`~$60K ARR` organic wedge toward `$6M ARR` SOM).
  - **10,000+ consented real-world outcome logs** powering continuous QLoRA post-training flywheels.
  - **10+ paid Decision-Simulation API pilots** across digital marketing, government/election & policy forecasting, and AI agent teams.

## 6. Standard Application Q&A (Canonical Answers — Zero Jargon)

- **What does your company do? (50 chars)**: We simulate behavior to end suffering.
- **Describe your product in 2 sentences**: Suffering is obsession — getting stuck in loops you cannot let go of at 3 a.m. Anicca builds Manager, an open-weight AI that simulates how someone will react before acting, then delivers the one word, joke, or silence that helps them let go — and powers end-to-end decision simulation for enterprises, governments, and AI agents.
- **Current stage / funding**: **Incorporated solo company** (100% founder-owned, self-funded ~$1K personal spend; no external institutional funding raised yet; relocating to San Francisco and ready for US Delaware C-Corp structure for US investors/accelerators).
- **Business model**: Consumer iOS subscription live today (`$59.99/yr`, `$0` ad spend) → **Decision-Making & Intervention Simulation API** for enterprises (digital marketing & product launches), governments (election & policy forecasting), and AI agent teams to simulate strategies and interventions end-to-end before acting.
- **Trillion-Dollar Path (SOM → SAM → TAM)**: SOM `$6M ARR` (`100K` organic US/JP iOS subscribers × `$59.99/yr`) → SAM `$600M/yr` (`~1%` of WHO's `970M` mental-disorder population × `$59.99/yr` + B2B pilots) → TAM `$1T+` Behavior World Model layer predicting how `8B` humans — and eventually every living being — react beneath every consumer, enterprise, government, and robotics AI.
- **Why now?**: Text generation is commoditized, but AI agents and organizations still act blindly without predicting how real people react; post-trained behavioral simulation models verified against real outcomes are the missing infrastructure layer.

## 7. Live Website Alignment (`https://aniccaai.com/`, synced 2026-12-15)

- **Identity**: **Anicca — the Simulation and Intervention Company.** ("The mascot is the face; Manager is the mind.")
- **Core Product Copy**: *"The 3am rumination. The loop you cannot stop. Anicca is the mascot who talks with you. Behind it, Manager simulates how people respond before acting — then delivers the one intervention that helps: a word, a joke, or silence."*
- **Surfaces (One intelligence, every surface)**:
  - **Live**: iOS (flagship intervention app: 3-minute quests, streaks/XP, living mascot), Socials (pre-simulated daily posts), Livestreams (YouTube Live mascot), Client work.
  - **In Development**: Chrome (`Anicca Aside`), Android, Enterprise (decision & behavior simulation API).
- **Unified Population Twin & Open Benchmarks**:
  - **270-person roster / 5,000-person population** for pre-intervention simulation & preregistration.
  - **Behavior Prediction Error (lower is better; 0.00 = perfect, 0.50 = coin flip)**: Grok `0.355`, GPT `0.356`, `Manager v1` `0.383` (calibrating — radically honest).
  - **Intervention Simulation**: `Preregistered 14`, `Resolved 0` (closing outcome resolution is #1 engineering priority).
  - **Society Simulation**: `Fully connected 0/30`, `Twin population 5,000`.
- **Scope Guardrail**: **Physical AI Cemetery is NOT part of the core Anicca pitch or product pillars** — exclude from all decks and accelerator applications.
