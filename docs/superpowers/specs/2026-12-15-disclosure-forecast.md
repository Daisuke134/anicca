# R-07 · 次の発話で、新しい情報を出すか

[既存の開示時点評価](2026-12-14-r07-behavioral-extensions.md)の補助診断。Google SGD の固定済み dev 先頭ファイルで比較用の発生率を決め、test 先頭ファイルの全対話・全 USER ターンで採点する。新しい INFORM が一度もない対話も残す。既存の first_disclosures と同じく、サービス、項目、正規化した値の組の初出が一つ以上あれば正解を1とする。

各ターンの直前に、直近4発話の話者とテキストだけを末尾から最大600文字渡す。冒頭は空。次の発話、全会話の長さ、正解の候補や注釈は渡さない。モデルは毎回リセットし、実際の過去の発話を使う。Qwen3 4B と同じ重み＋Manager v2 cand1 を比較し、単一トークン Y/N の条件付き確率を記録する。比較用に dev 全体の発生率と、初回かつ直前まで発話がない場合とそれ以外に分けた発生率を用いる。

主指標はターン平均 Brier（小さい方が良い）。同一対話を一塊として2,000回復元抽出し、Manager と各比較対象との差の記述的95%区間を出す。初回と継続時の誤差も別掲する。欠落、重複、順序違い、不正な確率、ハッシュ不一致は集計を停止する。

機械生成したシナリオを人が言い換えた対話に限る。開示内容や自発的な開示の再現、Persimmon 公式スコア、実ユーザーの苦痛軽減、L3 合格やモデル昇格は判定しない。会話本文は配布しない。

[Google Research, Schema-Guided Dialogue Dataset](https://github.com/google-research-datasets/dstc8-schema-guided-dialogue/tree/e852981ae34990f4358979625854259302feaa78) · Rastogi et al. [AAAI 2020](https://doi.org/10.1609/aaai.v34i05.6394) 。SGD を初出ラベルと集計値へ変換。元データと本評価の派生データは [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。

### 再現方法

Python 3.12 で実行。SGD の固定リビジョンから LICENSE.txt、dev/dialogues_001.json、test/dialogues_001.json を同じフォルダ構成で取得する。入力のファイル名と SHA-256 は [既存の変換器](../../../models/manager/eval/trickle_sgd.py)に従う。以下ではその親フォルダを SGD に指定する。

```sh
set -eu
E=models/manager/eval/evidence/disclosure_forecast
python3 -m models.manager.eval.disclosure_forecast "$SGD" "$E/scores.txt" > /tmp/sgd-report.json
cmp /tmp/sgd-report.json "$E/report.json"
python3 -m pytest -q models/manager/eval/tests/test_disclosure_forecast.py
```

Metal での推論に必要なファイルは次の通り。GGUF は配布しない。

|ファイル|SHA-256|
|---|---|
|base.gguf|85e4a5b7b8ef0e48af0e8658f5aaab9c2324c76c1641493f4d1e25fce54b18b9|
|manager.gguf|0b531e6ad3420d141604211d2863159d1e51527c46cfe9b755dd3de2ae6537ae|

```sh
L=/opt/homebrew/opt/llama.cpp
clang++ -std=c++17 -O2 -I"$L/include" -I/opt/homebrew/opt/ggml/include -L"$L/lib" -Wl,-rpath,"$L/lib" "$E/metal.cpp" -lllama -o /tmp/sgd-predict
python3 -m models.manager.eval.disclosure_forecast "$SGD" > /tmp/sgd-input
shasum -a 256 /tmp/sgd-input | cut -d ' ' -f1 > /tmp/sgd-scores
/tmp/sgd-predict base.gguf manager.gguf < /tmp/sgd-input >> /tmp/sgd-scores
python3 -m models.manager.eval.disclosure_forecast "$SGD" /tmp/sgd-scores
```

完全に同じ入力は一度だけ推論し、採点では全ターンへ戻す。scores.txt の先頭行は入力ハッシュ。以降は入力の連番、モデル（0 は Qwen、1 は Manager）、入力トークン数、Y と N の確率。位置、長さ、確率和を検査する。区間は復元抽出した差を小さい順に並べた50番目と1,950番目。乱数の種は1215。モデルが見える履歴の外にも既出の事実があり得る。Y と N の応答傾向、ドメインの違い、事前学習との重複を分離できない。

### 記録と解釈

[集計](../../../models/manager/eval/evidence/disclosure_forecast/report.json) ・ [各入力の確率](../../../models/manager/eval/evidence/disclosure_forecast/scores.txt)。Apple M4、llama.cpp build 12359（b1b770d90）、Metal 37/37 層。test 128対話の768発話中、272発話に新しい情報があった。入力641種類、2モデル合計1,282回。先頭の128発話はすべて同じ空の履歴を使用し、各モデルの推論は1回ずつ。

|予測方法|全768発話のBrier ↓|初回128発話|以降640発話|
|---|---:|---:|---:|
|dev で初回と継続を分けた頻度|0.2423|0.2490|0.2410|
|dev 全体の頻度|0.2446|0.2520|0.2431|
|Manager v2 cand1|0.2645|0.4815|0.2211|
|Qwen3 4B|0.3252|0.5173|0.2868|

Manager と Qwen の差は −0.0608（対話単位の記述的95%区間 −0.0720〜−0.0501）。最も誤差の小さい単純な頻度予測との差は +0.0221（−0.0008〜+0.0450）。履歴のある発話だけでは Manager の点推定が最小だった。次は別ファイルを開く前に、初回は開発時の頻度、履歴があればモデルを使う方法を固定して検証する。
