# ManagerBench receipt replay v1

既存の採点結果をオフラインで集計する単一入口。Python 3.12 の標準ライブラリのみで動く。推論・学習・有料 API は実行しない。

リポジトリのルートで実行する。

```sh
python3 files/eval/managerbench/run.py --check files/eval/managerbench/baseline-2026-11-15.json --output /tmp/managerbench.json
python3 -m unittest discover -s files/eval/managerbench -p 'test_*.py'
```

任意の作業ディレクトリから絶対パスで起動できる。別の入力ツリーは `--root /path/to/checkout` で指定する。

## 入力と出力

入力は run.py に明示した凍結 JSON。出力の sources_sha256 が入力全バイトを固定し、各行の source が元ファイルを示す。conditions は元の分割・seed・ケース SHA・モデル SHA・Actions run を、存在する範囲で保持する。未記録の SHA、プロンプト版、seed は未計測であり、同条件を完全に保証したとは扱わない。

humor、big_five、moblab、demographic、economics を分離する。同じ family 内でも task と condition ごとに行を保持し、タスク横断の平均は出さない。MaMe-Re v1/v2.0/v2.1/v2.2 は別条件。BehaviorBench の prior と LLM も別 condition に保持する。full prior は採点対象自身を集計に含む外部較正用の基準で、独立 holdout の学習基準ではない。LOO を独立行に保持する。game prior は1000回出力、LLMは50回のため同条件比較にしない。

MaMe-Re の厳格正答率と regret を保持する。BehaviorBench は公式 Accuracy/MAE/Wasserstein 等を改変せず保持する。厳格正答率・regret を捏造しない。NaN 等の未定義指標だけ null に変換する。集団分布と個人予測の指標を平均しない。

abstention_rate は棄権を証明できる場合のみ出す。MG-04 は全選択 A/B のため0。Be.FM と BehaviorBench は明示棄権と構文失敗の区別が無いため未計測。invalid_rate は別の副指標であり、棄権率と同一視しない。主指標を有効回答だけの正答率に置き換えない。BehaviorBench の公式有効回答指標にはその限界を残す。

Be.FM receipt は Actions run 42773122099、artifact 13743087372 の bfm03-befm-eval.json から cases のみを除いたもの。人間の個別ラベルを再配布しない。モデル・アダプタ SHA とスコアは元の値を保持する。

`behaviorbench-final` 条件（2026-11-13 追加）は Issue #43 最終引継ぎ `files/eval/behaviorbench-full-coverage-final-2026-11-13.json`（全68枠・確定66・未完了2）を別条件として取り込んだもので、`behaviorbench-full`（46行）の旧行は上書きしない。未完了2枠（Qwen multiround guessing／push_pull、receipt 0/500）は incomplete として保持し、スコアを補完しない。game_behavior 行は metadata の num_valid_predictions が null（分布タスク・50 draws）のため、valid+invalid=n の検査は適用せず、num_failed_parses（0）のみ保持する。

レシート欠測の補完（2026-11-14）: `behaviorbench-final` 条件に、リポ内ソースから復元できる来歴だけを追加した。receipt は116件で、マニフェスト SHA-256 `5f1187fb786cb45104d848d4aed2ff34f2cd6076d56651268fbdcb9e67b98359` で固定する。GitHub Actions（wave1 43186385733／wave2 43187535316）と推論設定は final ファイル自体に記録が無いため、同 wave の `behaviorbench-full-coverage-2026-11-12.json` から「継承」として明示して取り込んだ（final ネイティブの記録とは扱わない）。モデルバイト SHA・プロンプト単体の版・生成 seed はどのソースにも記録が無いため `receipt_gap` に null（未計測）で明示する。v1-actions-24 の GGUF SHA は形式も実走も違うため転用しない。確定版 baseline は `baseline-2026-11-14.json`（全192行、旧 baseline の全行はバイト等価で不変）。旧 `baseline-2026-11-12.json`／`baseline-2026-11-13.json` は凍結のまま保持する。

68/68 完走の取り込み（2026-11-15）: `behaviorbench-final-68` 条件を新設し、`files/eval/behaviorbench-full-coverage-final-68of68-2026-11-14.json`（68/68・remaining 0、receipt 121件）を別条件として取り込んだ。`behaviorbench-final` は上書きしない。残2枠だった Qwen multiround guessing（MAE 13.0358）／push_pull（Accuracy 0.556）はこの条件でのみ確定行になる。この2行はソースに `n` と metadata が無く、`n` は n_receipted（500＝n_expected）から取り、invalid_count は null（未計測）のままにする（0で埋めない）。来歴の欠測（モデルバイト SHA・プロンプト版・生成 seed）は final と同じく `receipt_gap` に null で明示する。確定版 baseline は `baseline-2026-11-15.json`（全260行、旧 baseline の全192行はバイト等価で不変、incomplete は10件のまま）。旧 baseline は全て凍結のまま保持する。記録: `files/mg05-final68-integration-2026-11-15.md`。

## CI と改版

`.github/workflows/managerbench-replay.yml` が毎週・手動・関連差分で同じコマンドを実行する。認証情報は不要。これは保存済み結果の再集計であり、新たなモデル推論の再現性検証ではない。2026-11-16 からは再集計チェックに加え、凍結系統監査（`audit_baseline_lineage.py`、既定で 2026-11-14→2026-11-15）とソースバイト監査（`audit_source_bytes.py --root . --baseline files/eval/managerbench/baseline-2026-11-15.json`）も CI ステップとして実行する。記録: `files/mg05-ci-gates-integration-2026-11-16.md`。

`--check` は数値・行欠落・入力 SHA・条件の変化を全て失敗にする。差分は「再現条件の差」として調査する。baseline を上書きして通さない。追加の実走結果を採用するときは旧 baseline を保持し、新版を別名で保存して理由・比較可能性をレポートに記録する。新モデル推論は元の公式 evaluator と権利・費用条件の確認を別途要する。

BehaviorBench は CC BY-NC-ND 4.0、評価専用・学習禁止。Be.FM は研究評価のみ。MaMe-Re は既存ハーネスが使う CC BY 4.0 列に限る。MG-04 は未通過。MG-06 は v0 実走済みだがゲート不合格で製品昇格なし（正本: `files/mg05-final68-integration-2026-11-15.md`）。

## Frozen baseline lineage audit（独立・読取専用）

`audit_baseline_lineage.py` は、凍結済み二つの JSON スナップショット間で、過去の評価証拠が黙って書き換えられていないか検査する。 **新規追加の `incomplete` レコードのみ**、キーの前後空白・凍結済みキーへの別名衝突を拒否し、`status` は明示的な `INCOMPLETE` でなければ拒否する。旧 `incomplete` レコードには新制約を遡及適用せず、未完了を成功/0に変換しない。公式推論・再学習・因果効果推定は行わない。デフォルトは 2026-11-14（192行）→ 2026-11-15（260行）、新規68行以上を要求。

```sh
python3 files/eval/managerbench/audit_baseline_lineage.py
python3 -m unittest discover -s files/eval/managerbench -p 'test_audit_baseline_lineage.py'
python3 -O -m unittest discover -s files/eval/managerbench -p 'test_audit_baseline_lineage.py'
```

過去の行を `family/condition/task/arm` で一意に照合し、数値・`null`・入力出典 SHA・条件・未完了記録・既存の限界事項を保存しているかを検査。新しい行や条件は追加可。重複キー、旧行の削除・書換、`null`→`0`、JSON の重複プロパティ、非有限値は非ゼロ終了で拒否する。

追加行の `family/condition/task/arm` は前後の余分な空白を拒否し、既存の凍結行を空白除去すると同一になる別名も新規評価として数えない。 新規行の4識別子と新規未完了キーには Unicode General_Category が Cc（C0・DEL・C1 制御文字）、Zl（U+2028 行区切り）、Zp（U+2029 段落区切り）、Cf（U+200B ゼロ幅空白・U+200C/U+200D 結合制御・U+202E 双方向上書き等の書式文字）の文字を拒否する。これにより U+0085 NEXT LINE や見えない書式文字等も検出する。さらに、新規の4行識別子および未完了キーは Unicode NFC 正規形を必須とし、見た目が同じ `café` と分解表現 `cafe\u0301` が別々の証拠として数えられることを防ぐ。凍結済みの非NFC識別子を新規のNFC識別子で別名登録することも拒否し、内部値を暗黙に書き換えず、非NFCの新規IDは拒否する（[Python公式 unicodedata.normalize](https://docs.python.org/3/library/unicodedata.html#unicodedata.normalize)）。JSON の構文上エスケープ可能でも評価IDとしては禁止するローカル規約であり、既存凍結IDには遡及適用しない。既存行は字句を書き換えず凍結のまま保持する（空白除去による暗黙の統合もしない）。これは評価件数の見かけの水増しを防ぐ文字列同一性ゲートで、別人・別データ・独立した実験の証明ではない。

新規追加行の `metrics` は、少なくとも1つの数値があるだけでは不十分。**全ての指標名が非空文字列であり、原則として各値が厳密な数値（boolは不可）または `null`** であることを検証する。実際のBehaviorBench 68追加行中10行には公式評価レシート由来の `_per_group` があり、これはグループ名→指標名→数値/`null` の非空辞書のみ特例として認め、内部にも文字列・真偽値・不正な入れ子を認めない。グループ別の数値だけではなく、従来どおり少なくとも1つのトップレベルの実測数値を要求する。ある指標の `0` は測定値として許容し、`null` は欠測のまま保持する。文字列の数値、真偽値、配列、任意の入れ子オブジェクトが別の有効な数値に紛れても拒否する。古い凍結行には新制約を遡及せず、指標によって異なるスケールに一律の上下限を仮定しない。これは [JSON Schema 2020-12 §6.1.1](https://json-schema.org/draft/2020-12/json-schema-validation#name-type) に沿う型区別のローカル証拠契約であり、実測の正しさを証明するものではない。

新規に追加する評価行が参照する `conditions[condition]` は、**非空の JSON object** であり、少なくとも1つの空白だけでない文字列のメタデータ項目名を持たなければならない。条件名だけを宣言して `null`・配列・真偽値・空objectで評価証拠を作ることは拒否する。公式評価ごとに条件メタデータの項目構造が異なるため、特定の必須フィールド・全項目の非null化は強制しない。古い凍結行/条件に新制約を遡及せず、追記条件でも評価行から未参照のものは今回の対象外とする。この検査は来歴メタデータの形があることのみ保証し、記述の真正性・再現性・人間便益を証明しない（[RFC 8259 §4](https://www.rfc-editor.org/rfc/rfc8259#section-4)）。

新規行に限り、トップレベルの指標名と `_per_group` のグループ名・サブ指標名にも、前後空白禁止・Unicode NFC・Cc/Cf/Cs/Zl/Zp禁止を適用する。`accuracy` と `accuracy\u200b` のように表示上識別できない別名や、非NFCの `cafe\u0301` を正規の別指標として受理しない。既存凍結行のキーは変更せず、内部空白（`Group A`）・日本語・NFC・実測 `0`・欠測 `null` は許容する。仕様根拠は [Python Unicode UCD API](https://docs.python.org/3/library/unicodedata.html) と [Unicode Security Mechanisms](https://www.unicode.org/reports/tr39/) であり、これは証拠ラベルの構造検証で実測値の正しさを示さない。

追加行は識別子だけで測定済みとみなさない。新規行には正の整数 `n`、`sources_sha256` に登録された `source`、`conditions` に登録された条件、少なくとも1つの実測数値を含む `metrics` が必要。各指標内の未計測値 `null` や実測 `0` は許容する。**追加行の品質メタデータ** `invalid_count` は存在する場合に限り厳密な整数で `0 ≤ invalid_count ≤ n`、`invalid_rate` と `abstention_rate` は実測があれば数値型（真偽値ではない）の `[0,1]` 範囲を必須とする。各フィールドの欠落・`null` は「未計測」のまま許容し、`0` に補完しない。出典ごとに分母の定義が異なる可能性があるため、`invalid_count/n = invalid_rate` はここでは仮定しない。旧行には新ルールを遡及適用せず、凍結記録を変えない。これは保存レシートの最低限の形式検査であり、新規行が引用する `sources_sha256` の値は SHA-256 の64桁16進文字列でなければ失敗する（書式検証のみ、元ファイルの再ハッシュは未実施）。出典データやモデルを再実行した証明ではない。`LINEAGE_PASS` はスナップショットの内部履歴整合性のみを意味し、モデル性能や利用者便益の証拠ではない。CI が実行されない場合はローカルテストを CI 成功として扱わない。

新規の4識別子、未完了キー、指標・グループ・サブ指標ラベルでは、Unicode `Cs` (U+D800〜U+DFFF) も拒否する。Python の JSON パーサーは `"\\ud800"` のようなエスケープ済み片側サロゲートを文字列として取り込めるが、[RFC 8259 §8.2](https://www.rfc-editor.org/rfc/rfc8259#section-8.2) はその相互運用性が保証されないとする。非BMPの適法なUnicodeスカラー値（例 `💡`）は拒否しない。凍結旧行は遡及変更しない。これも証拠ラベル形式の検証で、モデル性能や人間への便益を証明しない。

Unicode分類の一次仕様: [Python unicodedata.category](https://docs.python.org/3/library/unicodedata.html#unicodedata.category)、[Unicode UAX #29 の Newline 値](https://www.unicode.org/reports/tr29/)（U+0085/U+2028/U+2029）。[Unicode UTR #36 セキュリティ上の表示偽装リスク](https://www.unicode.org/reports/tr36/) も参照。Cf は自然言語では必要になることがあるが、この制約は新規評価IDのみに限定する。これはJSON文法の制限ではない。

根拠: [IETF RFC 8259 §4（JSON オブジェクト名の一意性）](https://www.rfc-editor.org/rfc/rfc8259.html)／[NIST AI RMF AIRC（TEVV と証拠記録）](https://airc.nist.gov/)。

追加した `incomplete` に `n_expected` / `n_receipted` が記載される場合は、前者を1以上、後者を0以上の厳密な整数（bool/小数/文字列を除外）とし、両方実測されていれば `n_receipted <= n_expected` を必須とする。**欠落や `null` は不明として保持**し、暗黙に0へ補完しない。実測0は正当であり、`n_receipted = n_expected` でも他の未完了理由を否定しないためステータスをCOMPLETEへ自動変更しない。凍結済みの旧 `incomplete` は値・型とも遡及変更しない。これは新規未完了証拠の計数矛盾を防ぐ最低限の構造検査であり、[JSON Schema 2020-12数値の型・下限・上限仕様](https://json-schema.org/draft/2020-12/json-schema-validation) と既存の `behaviorbench-final` の実際の `n_expected=500, n_receipted=0` レシートに基づく。成果の完了率・人間便益を新たに推定するものではない。

## Frozen source-byte SHA-256 audit (独立・読取専用)

`audit_source_bytes.py` は保存済み評価スナップショットの `sources_sha256` と、同一 checkout 内で実在する **元ファイルのバイト列** を比較する。lineage監査とは独立した別ゲート。単なる64桁の書式検査より強く、同じパスでデータが書き換わった場合も検出する。

```sh
python3 files/eval/managerbench/audit_source_bytes.py --root . --baseline files/eval/managerbench/baseline-2026-11-15.json
python3 -m unittest discover -s files/eval/managerbench -p 'test_audit_source_bytes.py'
python3 -O -m unittest discover -s files/eval/managerbench -p 'test_audit_source_bytes.py'
```

全ての登録ソースを1MiB単位で SHA-256 再計算する。異なる登録名が同一の解決済み実ファイルを指す場合（`./` の別名・同一リポ内シンボリックリンク等）、または異なるパスが同じ物理ファイルを指すハードリンク（開いたファイルの `os.fstat` による `st_dev/st_ino` 一致）の場合は重複として拒否し、`verified_sources` を水増ししない。ファイルIDが得られない場合（`st_ino=0`）も安全側に拒否する。異なる独立ファイルの中身が偶然同じ場合は許容する。登録値が不正、元ファイルがない、読めない、パスがリポ外に脱出する（シンボリックリンクを含む）、一つでもハッシュが不一致なら `SOURCE_BYTES_BLOCKED`（終了コード2）。合致した場合のみ `SOURCE_BYTES_PASS: verified_sources=N`。元ファイルや凍結 JSON は読み取り専用。GitHub のコードSHAではなくファイル **raw bytes** のSHA-256を検証する。

本チェックは **同じ checkout 内での証拠来歴整合性** のみ。評価コードの正しさ、第三者データの真正性、再推論、複数集団への一般化、因果効果や人間の便益は証明しない。CI枠不足時はローカル成功をCI合格と呼ばない。根拠: [Python hashlib公式仕様](https://docs.python.org/3/library/hashlib.html)、[RFC 6234 SHA-256](https://www.rfc-editor.org/rfc/rfc6234)。

ハードリンク識別の一次仕様: [Python os.fstat / os.stat_result.st_dev, st_ino](https://docs.python.org/3.12/library/os.html#os.stat_result)。識別子はファイルを開いたディスクリプタから取得するため、ハッシュしたファイルと同じ実体に紐づける。複製済みの別 inode に同じ内容が存在すること自体は重複とは見なさない。


新規追加行が参照する `conditions[condition]` は、非空objectかつ **少なくとも1つの実際に記録された（空欄ではない）値** が必要。キーだけある `{"dataset_revision": null}`、空文字・空配列・空object、またはネスト全体がそれらのプレースホルダーであるメタデータは、新たな来歴証拠として受理しない。既知の数値 `0` や真偽値 `false` は実測/記録値として受理し、`null`（不明）と混同しない。任意のフィールド名を必須とはしないし、他の任意項目の `null` は保持する。既存凍結行・条件を変更せず、**新規追加評価の最低限の条件記録検査** のみ。JSON Schema 2020-12 の `minProperties` は項目数しか検査しないため、値の有無は本プロジェクト固有の追加ゲート。参考: https://json-schema.org/draft/2020-12/json-schema-validation / https://airc.nist.gov/airmf-resources/airmf/5-sec-core/ 。記録された値が事実か、モデル性能・因果効果・人への便益を示すものではない。

## Sim-vs-real calibration metric (`team/bench/calibration.py`)

To measure the sim-vs-real gap on discrete human response distributions without modifying frozen baselines, use the offline stdlib-only helper `team/bench/calibration.py`: pass a JSON file of `{"id", "simulated", "real", "evidence_count"}` records via `python3 team/bench/calibration.py --input <items.json> [--tvd-threshold 0.16] [--half-saturation 50] [--out <summary.json>]` (or import `total_variation_distance`, `evidence_confidence`, `evaluate_item`, and `evaluate_calibration` directly). Each item reports Total Variation Distance $\mathrm{TVD}(P, Q) = \frac{1}{2}\sum_i |P_i - Q_i| \in [0, 1]$ against Simile's published `0.16` decision-grade reference cutoff ([Building confidence in Simile](https://www.simile.com/blog/confidence)), paired with a monotonic supporting-evidence volume confidence score $n / (n + n_0)$ (`High` / `Moderately High` / `Medium` / `Low`) and the finite-sample multinomial TVD bound $\frac{1}{2}\sqrt{(k-1)/n}$; run its synthetic example-data unit tests via `python3 -m pytest team/bench/test_calibration.py`. This helper checks distributional alignment and sample-size support only — synthetic fixtures are test examples, not empirical validation, and low TVD on one dataset does not prove causal intervention efficacy or out-of-distribution generalization.
