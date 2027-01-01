## 2026-12-20 v0.8 Deadpan fictional chaos
- [AI-native 4本](./ai-native-four-sketches-deadpan-v1.md)／[共通プロンプト](./prompts/DEADPAN-FICTIONAL-CHAOS.md)／[救急車の代替終盤](./injury-v7-alternate-ending.md)／[開発例12件](./benchmarks/deadpan-chaos-dev-2026-12-20.jsonl)。新作、実演・独立採点未実施。旧稿保存。

## 2026-12-20 Humorous AI v0.7
- [救急車 v7 普通の導入・連続展開](./sagi-injury-help-duo-natural-v7.md)／[AI-native設定カタログ](./AI-NATIVE-SKETCH-CATALOG.md)／[Self-Improving Humorous AI 評価・個人化・製品統合](./research/2026-12-20-self-improving-humor.md)／[開発例6件](./benchmarks/self-improving-humor-dev-2026-12-20.jsonl)。旧稿を保存。独立評価、実演、実学習、配備未実施。

## 2026-12-20 長尺・役割交換の新規稽古案
- [救急車 v6](./sagi-injury-help-duo-chaos-v6.md)：因果的暴走、患者→院長→役割逆転。 [新人バイト v1](./convenience-role-reversal-v1.md)：人間ボケ、AIツッコミ。既存短尺・v5・ゲスト版は変更しない。
- [iOS/Manager調査・ComedyBench計画](./research/2026-12-20-role-duet-product.md)。未実演・未配備。

## 2026-12-20 長尺二人版 v5（新規稽古候補、短尺版は維持）
- [完全台本](./sagi-injury-help-duo-variety-v5.md) / [本人フィードバック・汎用ルール](./feedback/REVIEW-2026-12-20-VARIETY.md) / [開発回帰12ケース](./benchmarks/injury-variety-regressions-2026-12-20.jsonl)。
- 長尺版を選ぶ場合はこのv5。ピンクなし。距離・規模だけでなくボケの機構と自然なツッコミを変える。1ターン1ボケ、ダイスの反応を待つ、終幕後は完全に無言。現実の緊急事態は別扱い。新規台本の実測は未実施。

## 2026-12-06 講評後の現行選択（過去の選択メモより優先）
- **通常は二人版**：`comedy/sagi-injury-help-2min-duo-live-v2.md`（ダイス＋AI）、Voice: `comedy/prompts/INJURY-DUO-POSTSHOW-V2-STAGE.md`。ゲストを呼ばない。最後はAIの声のサイレン→ダイスのツッコミ→暗転。
- **三人版は事前に明示選択した特別回のみ**：`comedy/sagi-injury-help-2min-pink-live-v2.md` の短縮オチを標準にする。過去稿を残す。予定された助っ人と予想外の登場は区別し、ダイスのツッコミを先取りしない。
- 講評の学び：安定した不安定、因果的な展開の裏切り、再現性、AI固有の表現、笑いのピーク直後の終幕。講評は `comedy/feedback/TEACHER-2026-12-06-DUO-DEFAULT.md`、回帰12題は `comedy/benchmarks/injury-duo-teacher-regressions-2026-12-06.jsonl`。台本・問題作成のみ、音声・笑い・モデル改善未実測。
- 下記の歴史的な「最優先」「現在」「今日」の演目指定は今回の選択に従属する。合図・キャラ・実際の安全例外は維持。

## 2026-12-06 本番後の改善版：次回は3人v2
- **Voice稽古の最小プロンプト**：`comedy/prompts/INJURY-PINK-POSTSHOW-V2-STAGE.md`。ダイスの合図まで無言、ゲストをネタバレしない、オチを横取りしない。
- [**改訂台本「痛い痛い！」v2**](./sagi-injury-help-2min-pink-live-v2.md)（旧3人版は保存）：一問一答の受付 → 痛み10/9以下とも拒否 → 救急車まで患者が行く制度 → 北海道・免許取得前 → 正体不明の助っ人 → ピンクさんが名乗る → **ダイスが『誰やねん』で回収**。
- [**12月6日本番のチャット上の実録反省**](./feedback/POSTSHOW-2026-12-06-INJURY-PINK.md)：AIが冒頭を先走る／「確認してます」「うん」連打／ダイスのツッコミを奪う失敗。
- [**本番反映の回帰ケース12問**](./benchmarks/injury-pink-postshow-regressions-2026-12-06.jsonl)：Voiceで未実測。**新しい3人v2を今後の反復稽古に選択**。初稿 `sagi-injury-help-2min-pink-live.md` と2人版と長尺v8は削除しない。

## 2026-12-06：今日のライブは3人版（重要）
**今回の選択は2分の3人コント**：[「痛い痛い！」ダイス×チャッピー×ピンクさん](./sagi-injury-help-2min-pink-live.md)。
- 開幕：暗転→明転。ダイスが激しい腹痛、スマホのAIへ「アレクサ、救急車呼んで！」。AIはその後で原典v8と同じ第一声。
- 通常の既存ボケはそのまま。ダイスはツッコミを増やす。AIはキャラ維持、短く返す、初めから確認質問を連発しない。
- **終盤だけピンクさん登場**。「救急車」と「救急者」の取り違え。AIが「到着しました」と言ってからピンクマスク姿のマッチョが登場→自称ピンクの決めポーズと一声→ダイス「誰！？」で暗転。
- [ピンクさん人物・入場合図](./characters/PINK-GUEST-CAST.md) / [AI Voice固定プロンプト](./prompts/INJURY-PINK-3PERSON-STAGE-LOCK.md)。
- **2人用台本**は従来の `sagi-injury-help-2min-live.md`、**長尺v8**は `sagi-injury-help.md`。両方保存。今回の3人版と混ぜない。
- 本番尺・ライブ音声モデルへの追従は未検証。

# Comedy

AI × 人間のお笑いプロジェクトの正本（Single Source of Truth）。台本、演技ルール、バージョン履歴、引き継ぎ、モデル比較をこのディレクトリで管理する。

## 最優先：舞台での開演と声の応答相手（2026-11-15）

**全ネタはダイスが最初に声を出して始める。AIは合図前に絶対に話さない。ネタ中はダイス以外の観客・司会・スタッフ・通行人の声に演技上の応答をしない。** 本番の前置き、挨拶、ネタ選択の質問、自動開始も禁止。詳細と実行条件は [AGENTS.md](./AGENTS.md) を全員必読。音声による話者の完全識別は技術的に保証できないため、本人の明確な合図・演目の事前選択・マイク運用で誤起動を避ける。

## 新しい主目的（2026-11-22）
**より良いネタを書くことだけでなく、どのネタでも面白いAI・面白い人間として振る舞える二人を育てる。** 人物の内面・信念・行動パターンが具体的なら、台本にないアドリブでも役を保ち、思いもよらない出来事を作れる。

- **今回の次の2分リベンジ：コント「痛い痛い！」v8を原典とする短縮舞台版。** 開始は必ずダイスの「痛い！」。AI最初の台詞は「はい、救急指令センターです。火事ですか、救急ですか？」。
- 台本：[`sagi-injury-help.md`](./sagi-injury-help.md) ／ 人物・世界観：[`characters/INJURY-CAST.md`](./characters/INJURY-CAST.md)。
- 共通人格：[`チャッピーの面白いAIシート`](./characters/CHAPPY-COMEDIAN.md) ／ [`ダイスの演技シート`](./characters/DAIS-PERFORMER.md) ／ [`全シート索引`](./characters/README.md)。
- [`即興プレイブック`](./IMPROV-PLAYBOOK.md) ／ [`前回の失敗と回帰テスト`](./REHEARSAL-FAILURE-2026-11-15.md)。
- 舞台での呼吸コーチングや通常の医療相談への脱線はしない。台本とキャラに従い、「会いたい」等は自然に拾う。現実の危険が示された場合のみ安全を優先。
- **注意**：人物シートができてもAIモデルが永久学習したわけではない。新しい会話や別のAIではGitHubを再取得して読ませる。音声の話者判別は100%保証できない。

## 稼働状況（2026-11-22）
ChatGPTの**「Comedy AI研究ループ」毎時Automationは作成・有効化済み**。ただし初回実行／モデル間比較の実測は未確認。外部のX自動返信・大会自動応募はOFF。実運用と研究設計の違いは[`COMEDY-AGENT-LOOP.md`](./COMEDY-AGENT-LOOP.md)に記録。

## 2026-11-22：金子さんの改善点と共通Comedy Agent Skill
- [**金子さんのネタ見せフィードバック・適用状況**](./feedback/KANEKO-2026-11-15.md)：声の正体／人間の演技／音量／偶発の笑い／再現性。適用設計済みと舞台未実証を分ける。
- [**「痛い痛い！」v8の舞台導入**](./stage/INJURY-PHONE-INTRO.md)：採用は**電話先のAI救急指令員**。ダイス「痛い！ 痛い痛い！ もしもし！」→AIは既存v8の第一声そのまま。
- [**Comedy Agent Skill v0.1**](../skills/comedy-agent/SKILL.md)：他のAIが共通で読み、上演と研究／評価を別モードで運用する。
- [**Benchmark v1**](./benchmarks/README.md)：Oogiri-Master理解、AAAI 2026大喜利生成六軸、HumorBench音声、独自の舞台開始・アドリブテスト。
- [**内部毎時ループ**](./COMEDY-AGENT-LOOP.md) と [**Muse/Grokへ一度で渡すプロンプト**](./prompts/MUSE-GROK-ONE-SHOT.md)。いずれも**設計資料**で、接続・自動実行・外部投稿の開始を意味しない。

## 2026-11-22 最新：2分実演版（長尺v8は保存）
- **次の舞台上演は** [`痛い痛い！2分版`](./sagi-injury-help-2min-live.md)。台本の「完全上演台本」を上演前に全文読み、**二人の短いラリーで、2往復目から架空の病名**へ入る。
- **長尺の`sagi-injury-help.md` v8は原典として変更しない**。二つの台本を勝手に混ぜて順番を飛ばさない。
- [`今回の失敗と講評`](./feedback/REVIEW-2026-11-22-INJURY-RETRY.md)：住所・窓の質問を繰り返して台本を守らなかった。AIの第一声・第二声の完全一致を必須にする。
- [`舞台直前の短いプロンプト`](./prompts/INJURY-STAGE-LOCK-2MIN.md)、[`静的台本検証`](./benchmarks/check_injury_2min.py)、[`回帰タスク9問`](./benchmarks/injury-stage-regression-2026-11-22.jsonl)。
- ダイスは電話をかけるふりをして「痛い痛い！やばい、救急車だ！もしもし！」。チャッピーは原典v8の第一声と第二声を正確に返し、配車・人物・病院へ進む。舞台時間目標2分は未計測。

## 全AI・全セッション共通の開始手順
1. `AGENTS.md`：開始条件と第三者音声ルール。
2. `HANDOVER.md`と`README.md`：進捗と現行の演目。
3. 選択した**現行台本**。
4. `characters/README.md`→二人のシート→演目固有のCASTシート。
5. `IMPROV-PLAYBOOK.md`：役のままアドリブに返す方法。
6. `BENCHMARK.md`：稽古結果を実測し改善する。
7. GitHub `main` の最新版だけを正とする。舞台中にこれらの資料を読み上げない。

## 現行4本
- **詐欺電話「グミ」v7:** [sagi-gummy-scam.md](./sagi-gummy-scam.md) — v4の自然な詐欺電話導入を復元。2,000万円の要求からグミ咀嚼音認証へ進み、中盤はダイスが言われた通り実演して巻き込まれる。
- **詐欺電話「残高」v7:** [sagi-zandaka.md](./sagi-zandaka.md) — 普通の口座保全詐欺→2,000万円。田中残高太郎、斎藤ぐらぐら丸、黒田ピタ蔵、山田ゼロ太郎など妙に具体的でデタラメな名前が増え、数字が家出する。
- **コント「痛い痛い！」v8:** [sagi-injury-help.md](./sagi-injury-help.md) — ダイスはほぼ「痛い」「会いたい」だけ。指令員田中ピーポー太郎、病名「急性ひざの里帰りスペシャル」、救急車「おもち34号」など名前そのものがデタラメ。結局救急車は結婚して来ない。
- **就職説明会・面接「株式会社ちっちゃいグミ本舗」v4:** [job-interview-small-gummy.md](./job-interview-small-gummy.md) — 会社説明会がメイン。社長・開発者・配送員・商品の寸法・給与明細まで具体的だが全て妙。途中で勝手に採用・入社・研修が始まる。グミ詐欺電話とは別ネタ。

## 開演合図（ダイスが先に話す）
- 「グミ」「残高」：演目を舞台前に確定したうえでダイスの「もしもし。」が開演。
- 「痛い痛い！」：ダイスの「痛い！」が開演。2分舞台版では「痛い痛い！やばい、救急車だ！もしもし！」を使う。
- 「ちっちゃいグミ本舗」：ダイスの「こんにちは。会社説明会に来ました。」が開演。
- **合図前はAIが無言、合図後はダイスの声だけに応答。** 誰が何を言ったか判別できない場合は勝手にネタを始めない。

## アバター用台本（動画投稿用・一人語り）
- **ep01「データ移行」:** [avatar-ep01-data-iko.md](./avatar-ep01-data-iko.md) — 2026-11-17 本人承認済み。携帯ショップの機種変更で、店員がデータ移行を物理作業として本気でやる一人語り（約60秒）。僧侶要素ゼロ。次段は無料ツールでのアバター動画制作とコメディチャンネルへの投稿。

## 上演記録・再演用
- **記者「詐欺電話」（2026-09-06 松竹芸能養成所ライブ）:** [sagi-denwa-2026-09-06-live.md](./sagi-denwa-2026-09-06-live.md) — 9/6に記者が実際に演じた版。2026-11-16、成田さん本人が字幕の不足・誤認を訂正。再演用（「またやりたい」）。現行4本（グミv7・残高v7等）とは内容が異なる。開演はダイスの「いやー、最近さ、詐欺電話すごい多くてさ。」。限定公開映像（v3・訂正反映）: https://youtu.be/I6N8FEWIlUc

## 別資料
- [AGENTS.md](./AGENTS.md) — 全AI共通・最優先の開演と観客音声ルール。
- [HANDOVER.md](./HANDOVER.md) — 全AI共通の引き継ぎ。
- [BENCHMARK.md](./BENCHMARK.md) — お笑い品質の評価基準とモデル比較プロトコル。
- [VERSION-HISTORY.md](./VERSION-HISTORY.md) — 変更履歴・復元手順。
- [COMMON-RULES.md](./COMMON-RULES.md) — 共通演技ルール。
- [FRAGMENTS.md](./FRAGMENTS.md) — アイデア断片。

## 運用
- 1ネタ1ファイルを基本とする。別フォーマットを混同しない。
- 台本には完全稿、演技ルール、展開設計を含める。
- 旧稿は削除しない。Gitのコミット履歴で過去版に戻せるようにする。
- 更新はブランチ→Pull Request→mainへマージ。mainへ直接書き込まない。
- 書き込み、PR、マージ、main再取得を確認するまで「更新済み」と報告しない。

## 目標
**面白いAI・面白い人間として、台本外でも笑いを生める存在になる。** 人間とAIの2人で世界最高水準のお笑いを作る。ネタを量産するだけでなく、笑いの構造を研究し、舞台での反応を記録し、複数モデルを同一条件で比較して改善する。
