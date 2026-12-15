# 長期行動モデルの採点監査と開発評価（2026-12-15）
状態: PARTIAL / DEVELOPMENT ONLY / NO PROMOTION.
ds007022 v2.0.0 CC0、固定リビジョン def70580b0765e3f4a70fbe979167b7a44422eed。過去の学習候補36人のSession 0のみ取得。公式sidecarには6×72主試行とあるが、実ファイルは36/36で各144主試行（各課題72）。原実験設定・原ログ不明。明示missは0件。5184刺激中5104 hit、80 incorrect、単一有効色と時間・ラベルの整合5181、複数応答3（1件は初回色が正答、2件は初回色n/aで後続に正答色）。Presentationのsimple_matchingは複数ログと単一採点の併存を説明できるが、この研究設定を証明しない。3件を曖昧として時系列上保持し採点・観測更新から除外。保護16人・後続時点は取得せず。
24人で4条件モデルを適合、12人の既知開発候補で1488 Queryを採点。Joint NLL population .124131/static .057586/online .019874/IID .035953/HMM .002522/open .047960。HMM-online差 -.017353、条件付き人物bootstrap95%[-.033742,-.000176]。開発・多重比較補正なし、分類NLLはonline .052043 vs HMM .052421。優越性・長期汎化・真の無回答予測未確立。EM30回、72 causal prefix tests、通常/-Oのreceipt/paramsバイト一致。HMMの潜在状態は心理状態ではない。Native Manager/正式ManagerBench集計/CI未達。
SU02/03: NAS原著（https://pubmed.ncbi.nlm.nih.gov/20155561/）の非執着は心的固着からの自由であり、反応速度の同義語ではない。トルコ語版NAS-7（https://pmc.ncbi.nlm.nih.gov/articles/PMC12821796/、2025-12-17 epub）は性別間測定不変性を支持せず。縦断不変性・利用権を別途確認。尺度項目転載なし。
Quiz: 1. 複数応答があれば最初の有効色を必ず正解として採用してよいか？ いいえ。設定と対応関係が不明。2. 開発データのHMM勝利は独立評価の勝利か？ いいえ。3. 144 vs 432 の差は自動補完すべきか？ いいえ。4. HMM遷移を数カ月間隔に直接外挿できるか？ いいえ。
Sources: https://github.com/OpenNeuroDatasets/ds007022/tree/def70580b0765e3f4a70fbe979167b7a44422eed ; https://neurobs.com/pres_docs/html/03_presentation/03_stimulus_presentation/02_button_responses/01_response_matching.htm

