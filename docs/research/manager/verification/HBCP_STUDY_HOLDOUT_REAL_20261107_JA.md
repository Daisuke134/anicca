# Manager Phase 9｜第三領域 HBCP 禁煙介入研究の実データ予測ベースライン

更新：2026-11-07。成果：**971の実人間由来RCT介入群、405研究**に対して、研究を丸ごとHoldoutする5分割の予測モデル評価を実行。Source dataのハッシュと入力の観測単位を厳密に記録する。これは**個人の禁煙成功・治療効果や個人因果効果の推定ではない**。

## 出典と元データ
Human Behaviour-Change Project（HBCP）、HumanBehaviourChangeProject/semantic-prediction、公開CSV：
https://raw.githubusercontent.com/HumanBehaviourChangeProject/semantic-prediction/main/data/hbcp_gen.csv

固定SHA256：eec4ba6ffc51961fda1308f690a97a60111d93858fa67ca19ffd4392fd49679b。元レコード971（公開臨床行動介入の**各Arm集約結果**）、研究ID405。CSV全99列から研究ID、armID、目的変数を除いたうえで数値に変換可能な**93特徴**を利用。原著のontology表現・RuleNNの完全再現とは異なる。元データの商用二次利用や派生訓練の正当性は公式規約・対象研究ごとに確認し、生の元データをGitに転載しない。

## 実際の実験・評価
研究ID=docでGroupKFold相当の決定的5分割。学習とテスト研究が重複しない。各foldの訓練だけで数値列の中央値補完・標準化・モデル係数推定を行う。比較モデルは訓練研究の結果平均（全件同じ予測）と固定Ridge(alpha=30)。**評価値は0〜100の禁煙成功率であり、モデル誤差の単位は百分率ポイント。**

| モデル | MAE（ポイント） | RMSE（ポイント） |
|---|---:|---:|
| 訓練研究の平均 | 9.98678 | 13.39275 |
| Ridge 30 | 9.92467 | 13.29815 |

MAE改善は**+0.06211ポイント**。研究ID405グループを単位に1000回再標本化した探索的95%区間は**[-0.46088, +0.51089]**でゼロを含む。したがって、Ridgeが確実に優れたという主張は採らない。モデルが実際の利用者を治療した、個人の介入効果が分かった、優れた共有Behavior Foundation Modelを新規学習した、とは認定しない。

## Phase9統合の位置づけ
既存のNature 2026（研究単位効果予測）、MaMe-Re（日本語ミームの集約人間評定）に加え、HBCP（禁煙行動変容に関するArm集約アウトカム）という第三領域を追加。それぞれの正解と尺度が異なるので**RMSEをそのまま平均して万能モデルのスコアにしない**。分割と基準モデルを統一した上で、各領域の強いbaselineに対する差で判断する。共通encoder同時学習の実証はまだない。

## 再現
実行スクリプト：products/manager/evals/hbcp_study_disjoint_lightweight.py
人工ソフトテスト：products/manager/evals/test_hbcp_study_disjoint_lightweight.py（5件合格）
機械可読結果：docs/research/manager/verification/HBCP_STUDY_HOLDOUT_REAL_20261107.json

    cd products/manager/evals
    python3 -m unittest -v test_hbcp_study_disjoint_lightweight.py
    python3 hbcp_study_disjoint_lightweight.py --output /tmp/hbcp_eval.json --bootstrap-reps 1000
