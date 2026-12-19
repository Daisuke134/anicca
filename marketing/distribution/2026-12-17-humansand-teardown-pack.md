# Multi-Channel Syndication Pack: `humans&` Full Teardown (2026-12-17)

- **Canonical EN**: `docs/research/manager/articles/2026-12-11-humansand-full-teardown-en.md` (`aniccaai.com/blog/manager-humansand-ampersand-en`)
- **Canonical JA**: `docs/research/manager/articles/2026-12-11-humansand-full-teardown-ja.md` (`aniccaai.com/blog/manager-humansand-ampersand-ja`)
- **Contact**: `keiodaisuke@gmail.com`
- **Data Integrity Rule**: Always explicitly disclose that `n = 20` ManagerBench head-to-head numbers are a **synthetic pilot (`is_synthetic = true`)**, strictly separated from real-world human-labeled telemetry (`is_synthetic = false`).

---

## 1. X (Twitter) — English Thread (6 Posts)

**1/6**
`humans&` raised $480M at a $4.48B seed valuation and shipped 5 interlocking pieces in 3 months: Persimmon (550B user sim), Ampersand (744B MoE), Boba, &Tutor v0.2 + Aside, and Co-Coding.

We benchmarked `Ampersand v0.1` against 4B–8B open-weight models on ManagerBench (n=20 synthetic pilot). Here's what actually transfers—and where open models win 🧵

**2/6**
The biggest architectural lesson from `humans&`:
1. Separate the **User Simulator** from the **Policy Model**
2. Force an explicit two-tool contract: `send_message` vs. `pass()`

Empty completions aren't restraint. Making `pass()` an explicit action is what makes knowing *when to stay silent* measurable and trainable.

**3/6**
In our `n=20` synthetic ManagerBench pilot (`is_synthetic=true`):
- **Ampersand v0.1 (744B closed)**: 0.95 (19/20, 10/10 restraint)
- **OSim-8B (8B MIT open)**: 0.90 (18/20, **10/10 restraint**)
- **UserLM-8b (8B open)**: 0.50 (0/10 restraint — great reactive twin, not a policy)

An 8B MIT model matched 10/10 silence restraint on the pilot.

**4/6**
Another myth: treating every "human-centric AI" lab as the same category.
The 2026 ecosystem splits cleanly into 6 layers:
- Coordination (`humans&`)
- Affective AV (`Hume`, `Sesame`, `Tavus`)
- Population Sim (`Simile`, `Aaru`)
- Social Roleplay (`SOTOPIA`)
- EQ/Humor Benchmarks (`EQ-Bench 3`, `HumorBench`)
- **Measured Causal Behavior Change** (`Anicca`)

**5/6**
Coordination optimizes smooth collaboration.
Behavior Change asks a harder question: *Did the user's clinging and suffering actually decrease in real life—without creating AI dependency?*

That's why we're pairing CORO off-policy RL + 5-axis multi-party eval + zero-PII human-labeled gates (`R-11` / `R-19`).

**6/6**
Full technical teardown (including exact run IDs, 6-layer map, and open ManagerBench v2 roadmap):
👉 https://aniccaai.com/blog/manager-humansand-ampersand-en

Building in open behavioral AI, social sim, or causal eval? Reach out: keiodaisuke@gmail.com

---

## 2. X (Twitter) — 日本語スレッド (6ポスト)

**1/6**
シード評価額$4.48Bで$480M調達した `humans&`。
Persimmon（550Bユーザー模擬）・Ampersand（744B MoE）・Boba・Aside・Co-Codingの5本柱を3ヶ月で出した設計を完全解剖し、オープンウェイト勢とManagerBench（n=20合成パイロット）で直接比較しました 🧵

**2/6**
`humans&` から今すぐ盗むべき設計は2つ：
① ユーザーシミュレーターとポリシーモデルの完全分離
② `send_message` vs. `pass()` の明示的2ツール契約

「何も出力しない」ではなく `pass()` を明示的な行動にすることで、初めて「空気を読んで黙る力」を学習・評価できるようになる。

**3/6**
ManagerBench 合成パイロット（`n=20`, `is_synthetic=true`）の実測：
・**Ampersand v0.1 (744B クローズド)**: 0.95 (19/20, 沈黙抑制 10/10)
・**OSim-8B (8B MITオープン)**: 0.90 (18/20, **沈黙抑制 10/10**)
・**UserLM-8b (8B)**: 0.50（常に発言するためポリシーではなく反応型ツイン向き）

8BのMITモデルが沈黙抑制10/10に到達したのは大きい。

**4/6**
2026年の「人間中心AI」は一括りではなく6層に分かれる：
1. 協調 (`humans&`)
2. 感情音声/映像 (`Hume`, `Sesame`, `Tavus`)
3. 集団模擬 (`Simile`, `Aaru`)
4. 社会目標模擬 (`SOTOPIA`)
5. EQ/笑い評価 (`EQ-Bench 3`, `HumorBench`)
6. **実測ベースの因果行動変容** (`Anicca`)

**5/6**
協調AIは「スムーズな会話」を最適化する。
Anicca が狙う行動変容AIは「依存を作らずに、現実の執着と苦痛を因果的に減らせたか」を測る。
だからこそ合成パイロットと実ユーザー計測（`is_synthetic=false`, Zero-PII）を完全分離し、R-11人間校正ゲートを敷いている。

**6/6**
6層マップ・全Run ID・A-8マルチパーティ5軸評価・iOS暗黙ゴールUXまでまとめた完全日本語版はこちら：
👉 https://aniccaai.com/blog/manager-humansand-ampersand-ja
技術ディスカッション・共同検証は keiodaisuke@gmail.com まで。

---

## 3. Substack — English Newsletter Draft

- **Title**: Inside `humans&` (Persimmon, Ampersand, CORO) — and Why Measured Behavior Change Is the Next Layer
- **Subtitle**: Benchmarking 744B Ampersand v0.1 vs. 8B MIT open weights on ManagerBench (n=20 synthetic pilot) + our 6-layer 2026 social-intelligence ecosystem map.
- **Body**:
  Use `docs/research/manager/articles/2026-12-11-humansand-full-teardown-en.md` verbatim, adding a 3-line personal opener:
  > Over the past week we ran head-to-head synthetic pilot benchmarks against `humans&`'s Ampersand v0.1 and mapped where coordination models stop and causal behavior-change models begin. Below is our full engineering teardown—with exact run IDs and an explicit boundary between synthetic pilot results and our upcoming real-world human-labeled gates.
- **Footer CTA**: Reply directly or email `keiodaisuke@gmail.com` if you're working on user simulation, off-policy RL (CORO/DR-DPO), or longitudinal human evals.

---

## 4. LinkedIn — English Technical Post

`humans&` raised $480M at a $4.48B seed valuation and shipped five tightly coupled pieces in three months: **Persimmon** (550B user simulator), **Ampersand** (744B MoE trained with CORO RLSF), **Boba**, **&Tutor v0.2 / Aside**, and **Co-Coding**.

We ran a head-to-head `n = 20` synthetic ManagerBench pilot (`is_synthetic = true`) comparing `Ampersand v0.1` against 4B–8B open-weight models and mapped the broader 2026 EQ / Social Intelligence / Simulation landscape.

Three findings worth sharing with builders and researchers:
1. **Explicit `pass()` beats implicit silence**: Separating the user simulator from the policy model and enforcing a strict `send_message` vs. `pass()` tool contract makes restraint measurable. On our `n = 20` synthetic pilot, MIT-licensed **OSim-8B** reached **0.90 overall (18/20)** and **10/10 silence restraint** vs. **Ampersand v0.1's 0.95 (19/20, 10/10)**.
2. **Coordination ≠ Behavior Change**: `humans&` owns human-AI coordination; Hume/Sesame/Tavus own affective AV; Simile/Aaru own population simulation. Almost nobody is closing the longitudinal **causal behavior-change** loop—measuring whether an intervention reduces clinging and suffering without creating AI dependency.
3. **Synthetic pilots are never real-world proof**: We strictly isolate synthetic pilot benchmarks (`is_synthetic = true`) from consented real-world app telemetry (`is_synthetic = false`, zero PII) as we build toward calibrated human-labeled R-11 gates and open ManagerBench v2.

Read the full breakdown (with exact run IDs and the 6-layer map): https://aniccaai.com/blog/manager-humansand-ampersand-en

Happy to compare notes with anyone building behavioral simulation, off-policy RL, or real-world evaluation pipelines — `keiodaisuke@gmail.com`.

---

## 5. Note — 日本語記事（公開パッケージ）

- **タイトル**: シード評価額6,700億円の `humans&` を完全技術解剖：744B Ampersand vs 8Bオープンモデル直接比較と、2026年「行動変容AI」6層マップ
- **本文**: `docs/research/manager/articles/2026-12-11-humansand-full-teardown-ja.md` をそのまま公開可能フォーマットとして貼付。
- **ハッシュタグ**: `#AI開発` `#LLM` `#強化学習` `#行動変容` `#Anicca` `#humansand`
