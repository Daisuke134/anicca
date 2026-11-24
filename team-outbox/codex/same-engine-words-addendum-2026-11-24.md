# 同一エンジン・言葉スキル追記の引き継ぎ

## 供給源と取り込み

供給源は `~/workspace/anicca-ops-codex-wake-vm/files/skills/anicca-words/SKILL.md` の合体（既製スキルの手順＋外の勝者＋自社勝者＋全カタログ）。既製スキルを installs 数で除外しない。SKILL.md と委任・追記・初回使用例を全文確認した。アプリ側カタログが正本で、スキル側はスナップショット。今回は起草・ローテーションの変更なし。

自社勝者4投稿を取り込み対象の筆頭として扱う。§3 に実読済み本文がある JP-1 の4句を無改変で既存 JA Supplemental JSON に追加。category → text array、growth.<category>.<index> の形式を再利用し、先行コミットの rest 4件のID・文言を保持。

| 対象（スキル §3） | 実測 | 今回の取り込み状態 |
|---|---|---|
| JP-1「メンタルが強い人の口癖５選」 | 再生75,495・いいね1,493・保存199、2026-11-24 | 実読済み本文4句を追加。表紙は本文対象外 |
| JP-2「メンタルが勝手に安定する口癖5選」 | 再生15,400、本人提示 | 個別URL・本文未取得。取得後の取り込み対象 |
| EN-1「5 affirmations to tell yourself every morning」 | 再生253,737・いいね1,975・保存355 | 個別URL・本文未取得。取得後の取り込み対象 |
| EN-2「5 affirmations for the week ahead」 | 再生112.9K、本人提示 | 本文未取得。取得後の取り込み対象 |

JP-1 出典: https://www.tiktok.com/@anicca.jp/photo/7621795876935355655

| 言語 | 本文 | カタログID |
|---|---|---|
| ja | なんとかなるって思ってる | growth.confidence.0 |
| ja | 今できることをやるだけ | growth.confidence.1 |
| ja | 失敗も経験のうち | growth.confidence.2 |
| ja | 自分らしくいればいい | growth.confidence.3 |

## 計測（固定した同一母数で比較）

指定 `~/workspace/tools/words-engine-diff/words_engine_diff.py` を無改変で実行。入力は隣の `same-engine-words-addendum-input-2026-11-24.md`。既存在庫の「文面:」「フレーズ:」166行を抽出し、後者のラベルだけ既存の「文面:」へ変換、§3 JP-1 の本文4句を追記した。新データ形式は追加していない。投稿在庫の全該当行を含むため、今回の取り込み選定（実測あり）より広い検証母集団となる。

- 自社勝者本文を含むユニーク母数: **455件**。
- 初回取り込み前（JA Supplementalなし）: **0/455（0.0%）**。
- 追記前（49e8b7d8f、JP-23取り込み済み）: **4/455（0.9%）**。
- 追記後: **8/455（1.8%）**。
- 自社勝者の実読済み4句だけ: **0/4 → 4/4**。原文との完全一致もPythonで確認。
- 未取得3投稿の本文は欠測。創作・フックの本文扱い・全4投稿取得済みとの主張はしない。

ツールの数値はNFKC・空白除去後の部分文字列一致。アプリ稼働時の表示検証ではない。初回報告の0/97は「文面:」だけを対象とした別の母数であり、455件の値と直接比較しない。

再実行（リポジトリルート、bash）:

```bash
git show 49e8b7d8f:apps/mobile/anicca-ios/aniccaios/Resources/ja.lproj/SupplementalAffirmations.json > /tmp/same-engine-ja-before.json
catalog_root=apps/mobile/anicca-ios/aniccaios
catalog_files=("$catalog_root/Services/QuoteProvider.swift" "$catalog_root/Resources/SupplementalAffirmations.json" "$catalog_root"/Resources/*.lproj/AdaptiveAffirmations.strings)
input=team-outbox/codex/same-engine-words-addendum-input-2026-11-24.md
python3 ~/workspace/tools/words-engine-diff/words_engine_diff.py "$input" "${catalog_files[@]}"
python3 ~/workspace/tools/words-engine-diff/words_engine_diff.py "$input" "${catalog_files[@]}" /tmp/same-engine-ja-before.json
python3 ~/workspace/tools/words-engine-diff/words_engine_diff.py "$input" "${catalog_files[@]}" "$catalog_root/Resources/ja.lproj/SupplementalAffirmations.json"
```

## 制作側引き継ぎ（本番未変更）

anicca-dist-production の各パック節に上表の言語・本文IDを記録する。JP-1 と制作パックの識別子を混同せず出典URLも残す。制作ジョブ本文には「言葉は anicca-words の合体から引き、本文ごとに言語とカタログIDを記録。プールにない本文は先にプール追加PRを統合してから使う」と記載する。既存JP-23の growth.rest.0–3 は変更しない。

残る3投稿は実スライド本文・個別URLを取得してスキル§3の証拠を揃えてから追加する。フックや推測文で代用しない。アプリ側変更の統合後、スキル所有者は既存手順でカタログスナップショットを再抽出する（今回スキル側の直接編集なし）。このコミットは未push・未統合のため本番反映済みとは扱わない。

## 検証と制約

- JSON解析、§3との原文一致4/4、既存ID/文言保持4/4、JA全8件の重複なし、計測母数への4句包含をPythonで確認。
- 既存 AffirmationCatalogTests.swift を8件と4句のID/本文照合に更新。ソート順が変わるため旧rest.0の確認はfirstではなくcontainsを使用。
- `swift --version` は command not found（127）。既存Swiftテスト・Xcodeのリソース読み込み・実機検証は未実行であり、合格を主張しない。
- `git diff --check` を実行。push・支払い・資格情報操作・制作ジョブ変更なし。
- 使用手順: `/home/hatch/.codex/plugins/cache/openai-curated-remote/superpowers/7.0.1/skills/using-superpowers/SKILL.md` と `verification-before-completion/SKILL.md`、上記 anicca-words。新しい動作コードは追加せず既存カタログ方式を再利用。
- 文書との差異: source-boundaryは `/home/hatch/Projects/life-manager-main` 不在でFAIL。originは `https://github.com/Daisuke134/anicca.git`、branchは `codex/same-engine-words`。Life Manager固定・別worktree・pushの旧規則に対して、今回の明示override（現checkout・現branch・commitのみ）を適用。スキル§4のJA件数も旧スナップショットで、先行commit以後はJA Supplementalを含む。
- Astra Advisorは利用可能ツールに無し。上記Superpowers手順で検証。
