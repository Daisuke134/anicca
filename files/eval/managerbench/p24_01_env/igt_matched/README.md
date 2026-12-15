# Matched-construct cross-study temporal prediction: IGT
2026-12-14 JST — P24.01 / SS21 PARTIAL, no promotion.

Matched-construct IGT temporal diagnostic on 10 independent studies: 341/66/210 participant rows, 23870/4620/14700 one-step trials, 600 CPU updates; val selects residual. Test residual NLL 1.105265, personal Markov 1.106331, intercept 1.105681, persistence 1.388537; residual vs personal Markov [-0.001065819983972375, -0.003054298064073202, 0.0008135611565225583], own vs donor [-0.6459845180260827, -0.7229221454184672, -0.5722095169957149]. Study-specific effects differ. 117600 scalar predictions audited, max metric error 2.87e-13; native supplementary 192 forwards on 16 cases, base/old Manager own 1.450932/1.396749, personal Markov 1.038762. No new neural training, no promotion; historical contamination unknown.

## Source and protocol
Steingroever et al. (2015) https://doi.org/10.5334/jopd.ak, dataset https://osf.io/8t7rm/ CC BY-SA 4.0, pinned download https://osf.io/download/5pfey/ SHA256 f1d2329fd881628d89d8d4bf1ead649f3590470fe8a5338f1e2b38a38f1ccebf. Data attributed to original creators; code and aggregate receipts only, no row-level data or derived weights released publicly. This does not assert commercial rights to any model trained on the data. See protocol for fixed splits. Study labels and anonymized within-study row IDs, not verified unique identities across all studies. Choice CSV header omits the leading row ID; initial parser failed before fit, corrected and independently checked row alignment. Past observed choices are allowed at each next-step forecast, not open-loop simulation; ZIP is readable before selection, not a strict blinded execution. No reward inputs. Payoff schedules may differ between studies. Historical training and base contamination unknown.

### Validation
|Model|NLL|Brier|Accuracy|ECE|
|---|---:|---:|---:|---:|
|intercept|1.109103|0.584975|0.5448|0.016442|
|markov|1.222012|0.657191|0.5013|0.009262|
|persistence|1.327103|0.718442|0.5013|0.198701|
|personal|1.249354|0.675177|0.4234|0.021490|
|personal_markov|1.111357|0.586325|0.5472|0.016778|
|population|1.360667|0.738555|0.2639|0.053647|
|residual|1.103796|0.581806|0.5470|0.021293|
|uniform|1.386294|0.750000|0.1513|0.098701|

### Test
|Model|NLL|Brier|Accuracy|ECE|
|---|---:|---:|---:|---:|
|intercept|1.105681|0.584938|0.5332|0.023570|
|markov|1.255166|0.675386|0.4697|0.033513|
|persistence|1.388537|0.756327|0.4697|0.230272|
|personal|1.261747|0.679419|0.4147|0.016429|
|personal_markov|1.106331|0.585383|0.5331|0.022555|
|personal_markov_donor|1.733635|0.896761|0.2784|0.267942|
|population|1.350553|0.733267|0.2996|0.017908|
|residual|1.105265|0.584427|0.5303|0.028909|
|residual_donor|1.751249|0.901547|0.2796|0.273701|
|uniform|1.386294|0.750000|0.1484|0.101633|

Per-study aggregate: {"Steingroever2011": {"intercept": {"accuracy": 0.6451127819548872, "brier": 0.4733470483650256, "ece": 0.02616150018411629, "nll": 0.9096723213656226}, "markov": {"accuracy": 0.6102756892230576, "brier": 0.5768992710205161, "ece": 0.10187272959203439, "nll": 1.0898525987465038}, "persistence": {"accuracy": 0.6102756892230576, "brier": 0.5876691729323309, "ece": 0.08972431077694225, "nll": 1.1150434356131713}, "personal": {"accuracy": 0.5218045112781955, "brier": 0.5946104835753474, "ece": 0.012053930902503902, "nll": 1.1063076922809278}, "personal_markov": {"accuracy": 0.6453634085213033, "brier": 0.4732973429577037, "ece": 0.026658111009751892, "nll": 0.9095588208515961}, "personal_markov_donor": {"accuracy": 0.2829573934837093, "brier": 0.9596349397870614, "ece": 0.3434436518220429, "nll": 1.9022832170758963}, "population": {"accuracy": 0.36290726817042607, "brier": 0.7259916299146666, "ece": 0.045407058737570234, "nll": 1.3332534910035108}, "residual": {"accuracy": 0.643609022556391, "brier": 0.47110775066328603, "ece": 0.021073842820963615, "nll": 0.9047701890164154}, "residual_donor": {"accuracy": 0.2839598997493734, "brier": 0.9684025196647076, "ece": 0.34976192478515156, "nll": 1.9453826034783204}, "uniform": {"accuracy": 0.12756892230576442, "brier": 0.75, "ece": 0.12243107769423558, "nll": 1.3862943611198908}}, "Wood": {"intercept": {"accuracy": 0.4915032679738562, "brier": 0.6265115315447748, "ece": 0.03044279288380262, "nll": 1.1787036657286651}, "markov": {"accuracy": 0.4173669467787115, "brier": 0.7120770483152183, "ece": 0.08395122595795138, "nll": 1.316753604421717}, "persistence": {"accuracy": 0.4173669467787115, "brier": 0.8191596638655463, "ece": 0.2826330532212886, "nll": 1.4904265153771221}, "personal": {"accuracy": 0.37478991596638656, "brier": 0.7110143205875877, "ece": 0.01986907959070019, "nll": 1.3196556250582119}, "personal_markov": {"accuracy": 0.49122315592903826, "brier": 0.6271399464506409, "ece": 0.028977044023422535, "nll": 1.1796379571351878}, "personal_markov_donor": {"accuracy": 0.2766573295985061, "brier": 0.873336986621253, "ece": 0.2398139063186949, "nll": 1.670805306534267}, "population": {"accuracy": 0.27600373482726426, "brier": 0.7359780788709549, "ece": 0.04149647460559157, "nll": 1.356997701009086}, "residual": {"accuracy": 0.4880485527544351, "brier": 0.6266434294299364, "ece": 0.03800034493649347, "nll": 1.1799590670565676}, "residual_donor": {"accuracy": 0.27796451914098974, "brier": 0.8766403186373922, "ece": 0.24536516024268337, "nll": 1.6789253491555791}, "uniform": {"accuracy": 0.1561157796451914, "brier": 0.75, "ece": 0.09388422035480859, "nll": 1.3862943611198906}}}. Paired within-study participant bootstrap (2000): {"personal_markov-persistence": [-0.28220605929726533, -0.32426825942549553, -0.2429041055195245], "personal_markov-personal_markov_donor": [-0.6273042621087819, -0.7018019260629286, -0.5568777877165213], "residual-intercept": [-0.0004159292415986409, -0.0018291663768928257, 0.0009567720255324655], "residual-personal_markov": [-0.001065819983972375, -0.003054298064073202, 0.0008135611565225583], "residual-residual_donor": [-0.6459845180260827, -0.7229221454184672, -0.5722095169957149]}. CI conditional on two test studies only. Residual advantage does not exclude zero; reversal in Wood vs Steingroever. Personalization contrast replaces both immediate last action and longer history, so not isolation of long-term memory. Validation selected residual without target refit.

### Supplementary native diagnostic
|Model|NLL|Brier|Accuracy|ECE|
|---|---:|---:|---:|---:|
|uniform|1.386294|0.750000|0.0625|nan|
|personal_markov|1.038762|0.584710|0.4375|nan|
|base_own|1.450932|0.765722|0.2500|nan|
|base_donor|1.861775|0.948140|0.1875|nan|
|base_none|1.591597|0.870773|0.0625|nan|
|old_manager_own|1.396749|0.754772|0.3125|nan|
|old_manager_donor|1.498982|0.799097|0.1250|nan|
|old_manager_none|1.543367|0.849836|0.0625|nan|

Total variation between two rotations: {"base_own": 0.2623018797603436, "base_donor": 0.3480517551797675, "base_none": 0.8691154787375126, "old_manager_own": 0.27481072419323027, "old_manager_donor": 0.29733526171185076, "old_manager_none": 0.20432455837726593}. 16 cases fixed after CPU experiment, no tuning; different history representation; no confirmatory inference. A/B/C/D conditional token probabilities, not full generated answer scores.

## Reproduce
Download source ZIP above, verify SHA, run experiment.py, audit.py. NumPy 2.5.5, Python 3.14.7 (main, Aug  5 2026, 10:29:49) [Clang 17.0.0 (clang-1700.6.4.2)]. Native diagnostic uses locally authorized Gemma2 MLX weights and historical adapter, native.py; hashes in native.json. Weights saved privately; scalar audit reloads and recomputes 8 own-history models, NLL/Brier/accuracy (not ECE/donor/native). Normal and -O CPU receipts identical; no independent optimizer replay. No new spend, no Colab, no production.

SU02/03: Sahdra et al. 2010 https://doi.org/10.1080/00223890903425960 distinguishes Buddhist release from mental fixation from Western attachment security. Turkish NAS-7 adaptation https://pubmed.ncbi.nlm.nih.gov/41408343/ (404/417 participants) reported lack of gender measurement invariance despite good reliability/fit. Neither study establishes Japanese within-person invariance, responsiveness or commercial rights. IGT choice prediction does not measure craving or diagnose suffering. No items reproduced, no intervention.

## Diagram
```mermaid
flowchart LR
  A[Six source studies] --> B[Smoothed Markov prior]
  B --> C[Residual or intercept]
  D[Two validation studies] --> E[Freeze selection]
  C --> E
  E --> F[Two held studies rolling forecast]
```

## Quiz
1. Does a CI crossing zero establish residual superiority? No.
2. Does rolling one-step forecasting prove open-loop trajectory accuracy? No.
3. Can IGT deck choice be interpreted as nonattachment? No.

# IGT：同一構成概念の研究間時系列予測
2026-12-14 JST / P24.01・SS21 PARTIAL / 昇格なし。
10研究617匿名参加者行、Train341・Val66・Test210。第21〜90試行の次のデッキを過去の観測選択から予測。CC BY-SA 4.0 https://doi.org/10.5334/jopd.ak / https://osf.io/8t7rm/ 。原データと個別予測・重みは公開しない。300更新×2。Valで残差を選択、Testは再調整なし。
|Model|NLL|Brier|Accuracy|ECE|
|---|---:|---:|---:|---:|
|intercept|1.105681|0.584938|0.5332|0.023570|
|markov|1.255166|0.675386|0.4697|0.033513|
|persistence|1.388537|0.756327|0.4697|0.230272|
|personal|1.261747|0.679419|0.4147|0.016429|
|personal_markov|1.106331|0.585383|0.5331|0.022555|
|personal_markov_donor|1.733635|0.896761|0.2784|0.267942|
|population|1.350553|0.733267|0.2996|0.017908|
|residual|1.105265|0.584427|0.5303|0.028909|
|residual_donor|1.751249|0.901547|0.2796|0.273701|
|uniform|1.386294|0.750000|0.1484|0.101633|
残差と個人Markovの差 [-0.001065819983972375, -0.003054298064073202, 0.0008135611565225583]、切片との差 [-0.0004159292415986409, -0.0018291663768928257, 0.0009567720255324655]。区間0を含み増分価値未証明。別人履歴との差は直前の行動も置換するため長期記憶単独の効果ではない。2研究内の参加者再標本化、研究間CIではない。独立スカラー監査117600予測、24指標、最大誤差 2.87e-13。
## ネイティブ診断
|Model|NLL|Brier|Accuracy|ECE|
|---|---:|---:|---:|---:|
|uniform|1.386294|0.750000|0.0625|nan|
|personal_markov|1.038762|0.584710|0.4375|nan|
|base_own|1.450932|0.765722|0.2500|nan|
|base_donor|1.861775|0.948140|0.1875|nan|
|base_none|1.591597|0.870773|0.0625|nan|
|old_manager_own|1.396749|0.754772|0.3125|nan|
|old_manager_donor|1.498982|0.799097|0.1250|nan|
|old_manager_none|1.543367|0.849836|0.0625|nan|
16ケース・192 forward、CPU結果後に補助診断を固定。新規ニューラル学習なし。歴史的汚染不明。予測対象は選択であり苦しみではない。
## SU02/03
トルコ語NAS-7研究 https://pubmed.ncbi.nlm.nih.gov/41408343/ では良好な信頼性と適合度にもかかわらず性別間測定不変性は支持されなかった。日本語・人物内不変性・反応性・商用権は別途検証。設問の転載や介入なし。
## クイズ
個人Markovの改善は長期軌道を生成できる証拠か？ 答: 観測履歴を使う1ステップ予測なので異なる。
残差が僅かに勝って区間が0を含む場合は？ 答: 優越性未証明、昇格なし。
