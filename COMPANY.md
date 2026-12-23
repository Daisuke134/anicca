# Anicca — Single Source of Truth (`COMPANY.md`)

**Canonical Location**: `Daisuke134/anicca/COMPANY.md` (Monorepo Root)
**Last Updated**: `2026-12-16`
**Scope**: THE ONE AND ONLY canonical company profile, pitch narrative, verified metrics, roadmap, and Q&A reference for ALL agents (`Instinct`, `Claude`, `Gemini`, `Codex`, `ChatGPT`, `Dots`, `Pally`, `Fo`, `Pickle`, `Boba`, `Muse`, `Grokbot`) and ALL external applications, investor decks, and outreach.

**Mandatory Agent Rules**:
- **ONE Company MD (Monorepo Root)**: `Daisuke134/anicca/COMPANY.md` is the single source of truth. All legacy pitch/Q&A files in `anicca-ops/team/applications/` (`COMPANY-PITCH.md`, `CANONICAL-ANSWERS.md`, `CANONICAL-PITCH-QA-2026-12-12.md`, `COMPANY-MASTER-10-CHAPTERS.md`, `PITCH-MASTER-2026-12-11.md`, `PITCH-CANONICAL-2026-12-14.md`) are **DEPRECATED — DO NOT READ FOR SUBMISSIONS**.
- **Canonical Pitch Decks (LOCKED — GitHub SSOT + 1-to-1 Google Drive Sync Mirror, NEVER spawn duplicate decks)**:
  - **Rule**: ALWAYS update the single canonical file in GitHub (`Daisuke134/anicca/pitch/`) first, then sync that exact binary to Google Drive and keep the canonical Drive mirror link here. NEVER create scattered duplicate slide decks.
  - **English (Global / US Investors)**: `Daisuke134/anicca/pitch/ANICCA-PITCH-DECK.pptx` (12 slides — Official 10 Chapters / 10C Storyselling, zero jargon, real founder proof photos + latest iOS screens + verified App Store reviews) · Google Drive Sync: `https://drive.google.com/file/d/1vgnNiHukGVO0Th-gc9VZh8xLt4SHGvLc/view?usp=drivesdk`
  - **Japanese (Japan Investors)**: `Daisuke134/anicca/pitch/ANICCA-PITCH-DECK-JA.pptx` (12 slides — identical 10C structure & Warm Stone/Terracotta design localized into natural Japanese) · Google Drive Sync: `https://drive.google.com/file/d/15E9rM716t_bY2hwU6Q4EJekrZV6VeGDj/view?usp=drivesdk`
- **ONE Contact Email**: `keiodaisuke@gmail.com` (NEVER use `anicca-agent@inkboxmail.com` on any application form).
- **ZERO Dissing Any Company**: NEVER criticize or speak negatively about Minchalle, Headspace, Calm, Finch, Muse, Mendi, Replika, or any other company or modality.
- **Clean-Room Data & IP Boundary**: NEVER put confidential third-party data or private participant records into Anicca repositories, decks, or external applications. Anicca trains and benchmarks strictly on public datasets (`Twin-2K-500`, `SimBenchPop`, `Psych101`, `Hillstrom`) and Anicca's own consented user outcome logs.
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

## 3. Product Pillars & Unified Digital-Twin Architecture

1. **Pillar 1 — The 3-Layer Simulation Stack (Digital Twins → Population World → Closed-Loop Intervention)**
   - **Layer 1 — Individual Digital Twins (Public Data Ready Now)**: Calibrates how a single human thinks, responds, and updates state using clean public behavioral datasets already integrated into our twin pipeline — **`Twin-2K-500`** (2,000+ real human personality & survey profiles, wired with leakage-prevention tests and Big Five `BFI-44` twin memory), **`SimBenchPop`** (20 population datasets, `n=7,167`), **`Psych101`**, and **`Hillstrom`** uplift data.
   - **Layer 2 — Population & Society World (`AniccaWorld`)**: Scales calibrated individual twins into a **5,000-person → 1M-agent society** built on **Google DeepMind Concordia** (generative entity-component agents) + **CAMEL-AI OASIS** (scalable social time & recommendation engine) + **`SocialInfluenceGraph`** (social-referent cascade seeding) across 5 surface GameMasters (`MobileApp`, `ComedyRoom`, `YouTubeLive`, `SNSMultimodal`, `OutreachPitch`).
   - **Layer 3 — Post-Trained `Manager` + Real-World Closed Loop**: `Manager` simulates candidate actions (a word, a joke, a nudge, a marketing campaign, a policy, or silence) inside `AniccaWorld` *before* acting, delivers the highest-expected-benefit intervention, and logs consented real-world outcomes back for weekly QLoRA post-training.
   - **Post-Training Results (Measured, Zero PII)**: `Manager v3` (QLoRA on `Qwen3-8B`) cut real-outcome prediction error by **21.9%** vs base (`0.5335` vs `0.6828` MAE; Spearman `0.6606`, `0` unparseable outputs on the shared 93-post dev split). Open-weight `Manager v0` (135M) beat its base model on **20/20** SimBenchPop datasets (`+31.2` points).
   - **Honest Stage Disclosure**: The live iOS app currently runs base `DeepSeek V4.1 Flash`; wiring `Manager` closed-loop simulation + outcome logging into production is active engineering priority #1.
2. **Pillar 2 — The Eval (`BehaviorBench` + Digital-Twin Benchmark + `verify.sh` Gates)**
   - **Public Sim-to-Real Scoreboard**: Compares `Manager` against frontier models at `aniccaai.com/open` by logging predictions *before* acting and scoring real-world human outcomes, paired with leakage-tested `Twin-2K-500` individual twin accuracy benchmarks.
   - **71/71 Automated CI Gates**: Every hourly flywheel cycle and Draft PR passes `sh scripts/verify.sh` (`COMPANY.md` SSOT check + 26 Promptfoo eval tests + 45 `models/manager/` unit tests). Synthetic data is strictly blocked from real-outcome calibration (`verdict: insufficient` when real labels = 0).
3. **Pillar 3 — Dual Monetization: Monetize Every Intervention + Sell Simulation API**
   - **Internal Monetization Across Every Intervention**: Anicca uses its own `Manager` + `AniccaWorld` simulation engine internally to launch and monetize *every* intervention surface — not only the flagship **iOS app** (`$59.99/yr` or `$4.99/mo`), but also **pre-simulated Comedy & short-form content** (brand/creator sponsorships), **24/7 YouTube Live mascot streams** (memberships, Super Chat, affiliate funnels), and **live client work**.
   - **External Decision-Making & Intervention Simulation API**: We sell the exact same twin + society simulation engine to enterprises (digital marketing & product launches), governments (election & policy forecasting), and AI agent teams so they can simulate human, agent, and societal reactions *before* acting.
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

## 5. YC / $1T-Trajectory Growth Plan — DAU & MRR (Powered by `AniccaWorld` Behavioral Simulation)

We do NOT plan like a small business or rely on static spreadsheets. We simulate our own company's growth inside **`AniccaWorld`** (calibrated `Twin-2K-500` digital twins + Concordia ECS + CAMEL-AI OASIS + `SocialInfluenceGraph`) aligned to **YC exceptional compounding (`>10%` weekly = `142×/yr`, Paul Graham *Startup = Growth*)** and AI-native dual-engine breakouts (consumer viral loops + high-ACV Decision-Simulation API):

- **Baseline Today (`2026-12-15`, Measured)**: **3.2 avg DAU** (`5` active last 24h) · **$16.47 MRR** (`6` paying subscribers, `$0` ad spend) · **67,761 organic views/7d**.
- **Month 1 — December 2026 (Hit `$10K+ MRR` NOW)**:
  - **Targets**: **500–1,000 DAU** · **$10,000–$15,000 MRR**.
  - **How**: Close **2 paid Decision-Simulation API / Client pilots at `$5,000/mo`** immediately this month (`$10K MRR` day-one enterprise wedge), wire `Manager` closed-loop into flagship iOS, and pre-simulate daily Comedy/Short-Form & 24/7 YouTube Live hooks through `AniccaWorld` social-referent cascades to scale weekly organic reach from `67.8K` → `500K+` views.
- **Month 3 — March 2027 (YC Demo Day Breakout)**:
  - **Targets**: **10,000–25,000 DAU** · **$75,000–$120,000 MRR**.
  - **Revenue Mix (MRR)**: Decision-Simulation API (`10–12` enterprise/marketing/AI-agent contracts @ `$5K–$8K/mo` = **`$50K–$80K MRR`**) + Pre-simulated Comedy & 24/7 YouTube Live sponsorships/memberships (**`$15K–$25K MRR`**) + Flagship iOS subscriptions (`2,000–3,000` paying = **`$10K–$15K MRR`**).
  - **Execution**: Relocate to San Francisco; run US + Japan pre-simulated viral loops; log `100,000+` real-world behavioral outcomes.
- **Month 6 — June 2027 (Series A / `$1T` Escape Velocity)**:
  - **Targets**: **100,000–250,000+ DAU** · **$300,000–$500,000+ MRR**.
  - **Revenue Mix (MRR)**: Decision-Simulation API (`20–30` Enterprise, Government/Election & AI-Agent contracts @ `$10K–$15K/mo` avg = **`$175K–$300K+ MRR`**) + Flagship iOS, Chrome & Android consumer subscriptions (`15,000–25,000` paying = **`$75K–$125K MRR`**) + Pre-simulated Comedy / Media / 24/7 Live Network (**`$50K–$75K MRR`**).
  - **Data Moat**: **`1,000,000+` consented real-world outcome logs** closing the weekly `Manager` QLoRA post-training flywheel — building the Behavior World Model moat.

## 6. Standard Application Q&A (Canonical Answers — Zero Jargon)

- **What does your company do? (50 chars)**: We simulate behavior to end suffering.
- **Describe your product in 2 sentences**: Suffering is obsession — getting stuck in loops you cannot let go of at 3 a.m. Anicca builds Manager, an open-weight AI that simulates how someone will react before acting, then delivers the one word, joke, or silence that helps them let go — and powers end-to-end decision simulation for enterprises, governments, and AI agents.
- **Current stage / funding**: **Incorporated solo company** (100% founder-owned, self-funded ~$1K personal spend; no external institutional funding raised yet; relocating to San Francisco and ready for US Delaware C-Corp structure for US investors/accelerators).
- **Business model**: Dual monetization powered by one engine (`Manager` + `AniccaWorld`): (1) we monetize every internal intervention surface — flagship iOS subscriptions (`$59.99/yr`, `$0` ad spend), pre-simulated Comedy & social sponsorships, and 24/7 YouTube Live mascot streams; (2) we sell the **Decision-Making Simulation API** (`$5K–$15K+/mo`) to enterprises (digital marketing), governments (elections/policy), and AI agents to simulate strategies end-to-end before acting.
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
