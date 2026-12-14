# P24.01 — Ordinal cold-start stress test (2026-12-14)
PARTIAL / DEVELOPMENT ONLY / NO PROMOTION. Data: Fokoue & Gunduz (2013), UCI Turkiye Student Evaluation, https://doi.org/10.24432/C5S02S, CC BY 4.0 https://creativecommons.org/licenses/by/4.0/. Derived aggregate predictions only; no original rows/IDs. Prior: Bergner, Halpin & Vie, https://doi.org/10.1007/s11336-021-09788-9 (MIRT inspiration, not a reproduction).
## JA
実回答5,820行、8既知質問から4未知質問の5段階回答を予測。学習3,435行、検証1,019行、評価1,366行（5,464回答）。授業コード・質問の分離のみ、人物ID・時間分離は不能。学習1800更新。検証選択 histogram+rank2 PCA のNLL .775873、Personal .808466、hist .793272、PCA単独 1.044787。RPS .283651 vs personal .314569。選択モデル−personal の交差bootstrap区間 [-.055757,-.007050]。ただし、学習と完全28回答一致のTest行783/1366。除外感度分析では選択モデル1.408963、Personal1.376362、hist1.351100と順位逆転。PCA追加の頑健な増分価値は未証明。重み再ロード・独立スカラー採点12/12、通常/-Oバイト一致。最新Managerの学習来歴未確認、実推論・Adapter更新なし。既存評価器正式統合なし。これは非執着や介入効果の証明ではない。
## EN
Five-class ordinal transfer from eight support items; course and item holdouts, not certified participant or temporal holdouts. Validation selected histogram + rank-2 PCA with test NLL .775873 vs personal .808466, histogram .793272 and PCA alone 1.044787. Crossed bootstrap conditional on this survey, only three held courses and four items. Excluding the 783 exact full-answer-vector matches reverses the advantage: combined 1.408963 vs personal 1.376362 and histogram 1.351100 (583 rows). Exact vectors need not identify people; this sensitivity is not an independent test. No adapter training, no native Manager score, no promotion. See frozen protocol, aggregate receipt, reproducible code. Baselines only, not formal MIRT. Existing source novelty checked only by known roadmap/registry/evidence paths.
## Figure (Test NLL, lower better)
```
Personal    0.8085  |========
Histogram   0.7933  |========
PCA         1.0448  |==========
Combined    0.7759  |========
Nonmatching subset: Personal 1.3764 / Histogram 1.3511 / Combined 1.4090
```
Quiz: Does five-way NLL equal binary NLL? No. Does course isolation certify person isolation? No. Does the primary improvement establish PCA value when the sensitivity reverses? No.
Reproduce: place official data.zip next to ordinal.py; Python+NumPy, OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 python ordinal.py; compare receipt and weights. No data archive committed.
