# P24.01 / SS21 Open-loop dynamic behavioral simulation (2026-12-15)
PARTIAL / DEVELOPMENT ONLY / NO PROMOTION. Manager prediction -> simulation. 既評価OSF f3t2a CC BY4, Schedule 4、324人、先頭20実測試行のみで初期化。固定報酬表と共通乱数を使い、以後70試行をモデル生成の選択・無回答・報酬だけで状態更新。4モデル×16 seed×324人×70 = 1451520生成試行。Markov+response Markov、PVL hybrid+Beta、Linear+Logistic（応答側は固定GRU entropyも利用）、GRU joint T1.2。学習なし。原データ実測の無回答/人 2.209877、報酬/人 33.385123（0..1正規化）。以下は16 seedの平均、W1は同数の参加者の経験分布間、TVはプールした5状態頻度・遷移同時分布・区間内無回答run長分布（5+まとめ、境界打切り）。
| Model | Timeout/person | W1 timeout | W1 reward | Frequency TV | Transition TV | Run TV |
|---|---:|---:|---:|---:|---:|---:|
| gru | 1.567515 | 0.659336 | 2.244032 | 0.036141 | 0.060982 | 0.027480 |
| linear | 1.702160 | 0.746914 | 2.080002 | 0.013911 | 0.030246 | 0.053352 |
| markov | 2.796682 | 1.465278 | 5.112975 | 0.155649 | 0.176835 | 0.120012 |
| pvl | 3.779707 | 2.269290 | 4.773000 | 0.139421 | 0.186944 | 0.041695 |

GRUは無回答分布W1とrun TVで最良、Linearは頻度・遷移・報酬分布で最良。GRU無回答率は前半10/次20/後半40で [0.026581790123456787, 0.023591820987654326, 0.020746527777777773]、実測 [0.026851851851851852, 0.030401234567901236, 0.03333333333333333]。長期で逆方向に推移し過小推定が蓄積。GRU−Linear 個人無回答件数MC平均のMAE差/paired participant 95%CI [0.04359567901234568, -0.11979166666666667, 0.2585117669753085]。独立研究・因果・社会環境接続・Manager本体更新なし。CPU逐次GRUと既存MLX GPU teacher-forced 16人の予測誤差 [3.321509500775477e-08, 5.6565462314139836e-08]。固定重みSHA確認、報酬表一致、正規化、生成報酬・再実行決定性・集計監査。通常/-O比較は別ログ。実際の将来行動は採点のみ、独立の予測器全体再実装・新規独立研究は未達。文献: https://doi.org/10.1038/s41586-025-09142-4 tiny RNN、SU02/03 https://doi.org/10.1177/25152459261479197 EMA無回答の補助変数とMAR仮定。無回答から苦しみを識別できない。NEXT: 固定したsource-only calibration/trajectory-aware model selection on fresh rights-cleared cohort; no tuning on this schedule. クイズ: 1-step NLLが最良でも長期分布が最良とは限らない（今回Linearが遷移TV最良）。

# Frozen open-loop behavioral trajectory audit (2026-12-15)
PARTIAL / DEVELOPMENT ONLY / NO PROMOTION. Retired OSF f3t2a CC BY 4.0, schedule 4, 324 people, real prefix 20 trials only, then 70 free-running trials with fixed exogenous reward table; 16 common-random-number seeds and four models, 1451520 generated trials. Markov+response Markov, PVL hybrid+Beta, Linear+Logistic (response logistic also consumes frozen GRU entropy), joint GRU T1.2. No fitting. Observed mean timeouts 2.209877, normalized reward sum 33.385123.
| Model | Timeout/person | W1 timeout | W1 reward | Frequency TV | Transition TV | Run TV |
|---|---:|---:|---:|---:|---:|---:|
| gru | 1.567515 | 0.659336 | 2.244032 | 0.036141 | 0.060982 | 0.027480 |
| linear | 1.702160 | 0.746914 | 2.080002 | 0.013911 | 0.030246 | 0.053352 |
| markov | 2.796682 | 1.465278 | 5.112975 | 0.155649 | 0.176835 | 0.120012 |
| pvl | 3.779707 | 2.269290 | 4.773000 | 0.139421 | 0.186944 | 0.041695 |

GRU best timeout-count W1 and timeout-run TV; Linear best action frequency TV, joint transition TV and reward W1. GRU predicted timeout rates across 10/20/40 steps [0.026581790123456787, 0.023591820987654326, 0.020746527777777773] vs observed [0.026851851851851852, 0.030401234567901236, 0.03333333333333333]. Underprediction grows. Paired participant bootstrap for GRU-minus-Linear absolute error of MC mean timeout counts [0.04359567901234568, -0.11979166666666667, 0.2585117669753085]; conditional on retired single schedule and finite simulation draws. TV on pooled joint transition counts, run lengths clipped at horizon boundaries and grouped 5+. Native MLX teacher-forced replay on 16 people agrees with CPU incremental state to [3.321509500775477e-08, 5.6565462314139836e-08]; frozen checkpoints verified, generated reward consistency, deterministic replay and aggregate audit. No production, expenditure, human interventions, new independent study or Manager LLM update. References: https://doi.org/10.1038/s41586-025-09142-4 ; SU02/03 https://doi.org/10.1177/25152459261479197 on missing EMA prompts and auxiliary variables. Nonresponse does not identify latent suffering. NEXT: source-only trajectory-aware calibration and model selection, evaluated on fresh rights-cleared independent cohort. Quiz: best one-step NLL does not guarantee best rollout transition TV.
