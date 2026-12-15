# 有効トークン加重勾配蓄積と順序不変性の実学習（2026-12-14 JST）
P24.01 / PARTIAL / 開発診断 / 昇格なし。

有効トークン1対3で、全バッチ勾配に対する相対L2誤差は加重平均 0.00084321、均等平均 0.434908。実MLX勾配比較、事前固定した許容条件を通過。両armはRank2、同一初期値・データ・順序・4 Adam更新、CE単独と意味対応後の対称KLを追加した条件。
開発8件 NLL Base 0.710519 / CE 0.713604 / 不変性 0.719037 / Uniform 0.693147 / Personal 0.791485。
回答順序平均確率差 Base 97.6960pt / CE 97.0799pt / 不変性 96.0940pt。対照差NLL 0.005433、95%区間 [-0.002953352184944233, 0.019689032036227943]。順序差の対照差 -0.9859pt、95%区間 [-2.004929631948471, -0.33365653827786446]pt。別プロセス監査 16 pair記録、48推論、最大採点差 2.77e-08。
旧開発データであり新規独立研究ではない。勾配重み付けは損失マスクを意図的に変えた診断、MLX標準Trainerの修正・実運用は未実施。基底汚染・歴史的Manager来歴不明、モデル昇格なし。

## 図・講義
1 token + 3 tokens → 損失和 / 4 → 1回のOptimizer更新。個々の平均損失を足して2で割ると同じ目的関数ではない。
A/Bの回答提示を反転 → 意味順序に戻す → 対称KL → 学習損失に加算。順序一貫性と予測精度は別。
## クイズ
1. 1対3のトークン重みは？ 25%対75%。
2. 不変性の達成は精度改善か？ いいえ。
3. 過去に評価済みのデータで昇格可能か？ いいえ。

## SU02/03 parallel measurement literature
The 2025 WARN-D measurement tutorial (https://pubmed.ncbi.nlm.nih.gov/41196735/, doi:10.1037/pas0001410) distinguishes between-person, within-person and person-specific reliability in intensive longitudinal data. Huang and Weng (2012), https://pubmed.ncbi.nlm.nih.gov/26814605/, derive distinct reliability estimates for aggregate and within-person-centered EMA scores. The author NAS page https://non-attachment.com/nonattachment-scale.html states that candidate momentary diary items are unvalidated and research/clinical use is free; Japanese commercial rights remain unknown. Proposed gate for voluntary nonattachment EMA: evaluate within/between-person factor structure and reliability separately, time/context measurement invariance, missingness and responsiveness, then independently evaluate causal benefit and autonomy. No scale items copied, no data collection, no validation or suffering-cessation claim.
