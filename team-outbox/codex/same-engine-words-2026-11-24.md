# 同一エンジン実装・制作側申し送り

追記: 供給源・自社勝者の取り込み・最新の計測と制作IDは [追加引き継ぎ](same-engine-words-addendum-2026-11-24.md) を参照。以下は初回実装時の記録。

JA は既存の category → text array JSON と growth.<category>.<index> を利用。
QuoteProvider.all(.ja) は基本プール＋JA supplemental＋既存 adaptive を返す。
EN と他言語の既存挙動、既存IDは維持。配列は追記専用（並べ替え禁止）。

## 初回取り込み

参照: ~/workspace/goals/anicca-revenue-growth-as-life-manager/hidden_files/ の
 distribution-material-stock-2026-11-10.md と posts-ledger.md。
READYのJP-/FZパックと台帳の実測を照合し、JP-23を選択。
台帳: 2026-11-21 23:30枠6件の+24h確定値、JP-23 再生79。
投稿: https://www.tiktok.com/@anicca.jp/photo/7710632006048238869
在庫はREADY表記だが台帳では公開済みという不整合あり。
勝者基準を超えたとの主張はしない。今回の指示の「+24h実測あり」で選択。
FZJ1/FZVJの固定勝者の数字は、そのパック自身の実測として流用しない。

| パック | スライド本文 | カタログID |
|---|---|---|
| JP-23 | 今日もよく頑張った | growth.rest.0 |
| JP-23 | 夜は考えすぎない時間 | growth.rest.1 |
| JP-23 | 明日の私に任せよう | growth.rest.2 |
| JP-23 | 静かな夜に心を休める | growth.rest.3 |

## 制作ジョブ側で行うこと（外部ジョブは未編集）

anicca-dist-production は各パック節に各スライド本文の言語とカタログIDを記録する。
本文は該当言語のQuoteProviderプールと完全一致させる。
プールにない文は先にプール追加PRを作成・統合してから使用する。
フックやキャプションは本文IDの対象外。配信計測もこのIDへ紐付ける。

## 検証

指定 words_engine_diff.py を実装前後に実行。
前: 0/97 (0.0%) → 後: 0/97 (0.0%)。
このツールは「- 文面:」のみ対象でJP-23の「- フレーズ:」を読み取らない。
したがって改善率を捏造しない。JP-23原文4件のJSON完全一致は別途検証（4/4）。
AffirmationCatalogTests.swift にJAカタログの件数・ID・原文チェックを追加。
Swiftテストは実行不可: swift --version が command not found (127)。
Linux環境のためXcodeでのバンドル読み込み・既存Swiftテストの合格は未確認。
JSON整合性・原文完全一致・git diff --check を検証。
使用スキル: /home/hatch/.agents/skills/using-superpowers/SKILL.md、test-driven-development/SKILL.md。
Astra Advisor は利用可能ツールに無し。外部反映・push・PR作成なし（今回指示）。
