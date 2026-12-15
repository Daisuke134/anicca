# 研究間の凍結有界行動モデル転移（限定診断）

2026-12-16 | PARTIAL / NO PROMOTION

PARTIAL frozen coarse affect proxy, Scharbert IRW v12 CC BY4, 1316/2783 people (1467 excluded), 18424 support + 18424 future observed reports, 0 target shared updates; own HMM joint 1.509616 vs state-only 1.530637 (delta -.021022 CI[-.029280,-.013150]); own categorical 1.523403 vs donor 1.749747; source ZOIB 1.773794 vs clipped Gaussian 1.780844. 3978 independent checks max8.88e-16; normal/-O byte identical; different scale/clock proxy, no missingness/measurement equivalence/LLM promotion.

| Model | Marginal NLL | Joint NLL | Brier | MAE | 90% coverage | Width |
|---|---:|---:|---:|---:|---:|---:|
| donor_categorical | 1.749747 | 1.749747 | 0.806499 | 1.099899 | 0.935682 | 4.232523 |
| donor_hmm | 1.728015 | 1.639332 | 0.801150 | 1.097821 | 0.942195 | 4.292553 |
| own_categorical | 1.523403 | 1.523403 | 0.734794 | 0.991037 | 0.973567 | 4.232523 |
| own_hmm | 1.547173 | 1.509616 | 0.745600 | 0.987676 | 0.979483 | 4.292553 |
| source_clipped_gaussian | 1.780844 | 1.780844 | 0.805104 | 1.105327 | 0.912125 | 4.000000 |
| source_zoib | 1.773794 | 1.773794 | 0.810751 | 1.109725 | 0.912125 | 4.000000 |
| state_only_hmm | 1.599607 | 1.530637 | 0.763522 | 0.986496 | 0.972264 | 4.329407 |
| uniform | 1.791759 | 1.791759 | 0.833333 | 1.141880 | 1.000000 | 5.000000 |

| Contrast | Delta | 95% CI |
|---|---:|---|
| own_categorical-donor_categorical | -0.226344 | [-0.246028, -0.207069] |
| own_categorical-source_zoib | -0.250391 | [-0.270084, -0.231676] |
| own_hmm-donor_hmm | -0.129717 | [-0.140731, -0.118817] |
| own_hmm-state_only_hmm | -0.021022 | [-0.029280, -0.013150] |
| source_zoib-source_clipped_gaussian | -0.007051 | [-0.010689, -0.003296] |
| state_only_hmm-own_categorical | 0.007234 | [-0.006228, 0.020921] |
| state_only_hmm-source_zoib | -0.243156 | [-0.255071, -0.230687] |

不同尺度（強度0–100と同意1–6）、等幅6区間は測定不変性を保証しない。報告順の時計は予定通知時計とは異なる。回答欠測・実時間・元研究QC適格集合・歴史的Manager汚染は未検証。28件以上の回答者だけの評価で1467人除外。対象研究の集団平均を学習していないため転移診断に限定。個人属性・日時は解析に使用せず、原CSVは削除済み。原同意書未確認。正式ManagerBench・LLM・本番未実行。

原論文の倫理審査2020-54-MB、参加同意を確認。原論文主解析1341人とIRW全表2783人は異なる範囲。SU02/03: ES-16原著では73人の再検査相関0.87（2〜6週）。尺度の反応性、縦断測定不変性、利用条件は未確認。幸福感を非執着と同一視しない。

クイズ: 6段階に変換すれば測定不変性が成立するか？ 答: いいえ。欠測した通知の数を報告順で復元できるか？ 答: いいえ。

Scharbert et al. (2024-02-20), https://doi.org/10.1038/s41467-024-44693-6 ; IRW https://itemresponsewarehouse.org/tables/scharbert_2024_esm_affect/ (v12.0, CC BY 4.0); openESM https://doi.org/10.3758/s13428-026-03112-y ; source Dejonckheere https://doi.org/10.1080/02699931.2018.1524747. SU02/03: https://opus.lib.uts.edu.au/handle/10453/143104 and https://pmc.ncbi.nlm.nih.gov/articles/PMC7350915/.
