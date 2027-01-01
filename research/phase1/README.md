# Phase 1 batch diagnostics / 2026-12-01
Public evidence for bounded, no-training tests. Scope: real licensed weight ranges and local engineering/simulation only; no native GPU, model promotion, real-world human benefit, payment, or production action.
- H36: Apache-2.0 SmolLM2 base/instruct pinned revisions; same 262144-byte BF16 q_proj prefix, XOR + zlib6 174629 bytes vs full zlib 211532; lossless roundtrip. 111200 zero delta bytes. Not a successive RL step or GPU weight sync. Source https://humansand.ai/blog/gpu-accelerated-weight-teleportation .
- H43: independent Axelrod cultural diffusion implementation (https://doi.org/10.1177/0022002797041002001), synthetic 10x10 grid, 5 features, q 2/5/20, 10 seeds per condition, 50k step cap; mean distinct cultures 1.8/5/49.5, absorbed 5/2/8 of 10. Finite horizon, not equilibrium or human-data validation.
- AC16: SQLite child killed before commit, new child committed, duplicate retry; exits 9/0/0, persisted counts 0/1/1. Local fixture, not native Temporal or live production; https://docs.temporal.io/durable-execution .
- AC19: one allowed + nine denied local synthetic policy cases, not native OPA or independent security isolation; https://www.openpolicyagent.org/docs/policy-language .
- H42: two-action example stale behavior(.5,.5), target(.9,.1), ratios 1.8/.2, KL(target||behavior)=.368064, expected ratio1. Not long-horizon RL.
- H46/H47: Python exact and native webppl@0.9.15 enumeration, Node v25.6.1, posterior .8/.2; https://probmods.org/ and https://webppl.org/ . Original small illustrative model, no human validation.
- AC13/AC34/AC38: actual existing book chapter excerpt converted via Pandoc 3.9.0.2 to HTML and EPUB, zip integrity/title/lang/mimetype check; missing source chart explicitly omitted. Ephemeral Ed25519 test signature: modified verify rc255, restored rc0. No PDF, accessibility audit, actual trusted signing, artifact retention, deployment, live canary or publication.
## Reproduce
`python3.12 batch_diagnostics.py` (public HTTP requests capped, no weights persisted)
`npm exec --yes --package=webppl@0.9.15 -- webppl cognition.wppl` (isolated temporary npm cache recommended).
`receipt.json` includes actual results and limits. The Pandoc/signature test used an internal research book excerpt, source blob and exact measured aggregate included; separate public reproduction script not yet added. No secret or customer data in this PR.
## JA summary
一つの研究ループから複数の独立検証を実行。実モデルの差分復元、障害時の冪等性、ポリシーの拒否条件、文化伝播、ベイズ推論、書籍の形式変換を実測した。GPU・本番・人間の利益の証明ではない。全45項目の個別合格条件と残存課題は既存の社内ロードマップに記録する。
## EN summary
Batch evidence enables parallel research without treating a handoff, source audit or synthetic fixture as end-to-end validation. The next phase requires artifact recovery, independent public evaluation, authorized real intervention outcomes, and lawful operational controls.
