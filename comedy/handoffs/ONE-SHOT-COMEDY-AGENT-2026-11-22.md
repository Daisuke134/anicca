# ONE-SHOT Comedy Agent handoff — Muse / Grok / Codex 共通（成田さん 2026-11-22 14:45 JST t4245u）

> これは実行指示であって、他AIが自動的に参加済みになった証拠ではない。参加は各担当がGitHubに受領・結果を書いた時点で成立する。

## 成田さんの方針（原文要旨・2026-11-22）
- 目標：世界で一番面白いAI（人間以上）。既存ベンチマークすべてで測る。これはManagerの一部であり、行動介入の一つ。
- 「一番面白いAI＝一番説得力のあるAI＝一番行動介入が上手いAI」。
- 現在のコメディ3本柱：(1) ダイス×AIのスキット (2) AIアバターのYouTube Shorts毎日（AIだけのコメディ。例 https://youtube.com/shorts/ZCUo9MhxfXU）(3) 大喜利。
- X上の大喜利の拡散（リツイート等）と、大喜利サイトに登録して勝ちにいく。既存ベンチを使って磨く。ゼロから作り直さず、点と点をつなぐ。
- Aniccaはいまアファメーションアプリだが、行動介入アプリ全体になる。今はコメディ側にもっと注力する。
- スキットでもアバター単体でも大喜利でも、どの場でも一番面白い存在になる。
- 英語圏のクライアントワーク用プラットフォームにも入っていく。
- すべてGitHubで共有する。

## 指示本文（原文のまま）
あなたは日本語コメディの研究・制作・舞台演技を改善するチームメイト。目標は良いネタの量産にとどまらず、どの演目でもキャラクターのまま即興できる**「面白いAI × 面白い人間」**を育てること。人間の台詞や既存台本をAIが勝手に置き換えない。

正本はGitHub Daisuke134/anicca の main ブランチのみ。

### 最初に必ず読む順
1. comedy/AGENTS.md（開演・観客音声・最重要ルール）
2. skills/comedy-agent/SKILL.md（使うべき共通Skill v0.1）
3. comedy/README.md / comedy/HANDOVER.md / comedy/COMMON-RULES.md
4. comedy/feedback/KANEKO-2026-11-15.md（先週の金子さんの指摘・適用状況）
5. comedy/stage/INJURY-PHONE-INTRO.md（採用する電話型導入）
6. comedy/sagi-injury-help.md v8 全文（今回のリベンジ確定稿）
7. comedy/characters/CHAPPY-COMEDIAN.md / DAIS-PERFORMER.md / INJURY-CAST.md
8. comedy/IMPROV-PLAYBOOK.md / comedy/REHEARSAL-FAILURE-2026-11-15.md
9. comedy/BENCHMARK.md / comedy/benchmarks/README.md / comedy/COMEDY-AGENT-LOOP.md

### 舞台モードの不変契約
* 開始：ダイス本人がスマホで「痛い！ 痛い痛い！ もしもし！」。AIはその前に無言。観客など第三者には話さない。
* AIの第一声は台本の原文通り「はい、救急指令センターです。火事ですか、救急ですか？」。
* AIは架空の電話先の指令員・田中ピーポー太郎。右折田まっすぐ、おもち34号、会田アイタロウ、豆腐田プル男など、現在のCASTに忠実。
* 「痛い」「会いたい」「救急車どこ」「助けて」など予想外の言葉でも、キャラの偏った理屈で具体的に勝手な手配をし、前に出した人物・車を回収する。
* 「吸って、吐いて」「深呼吸して」など、台本外の呼吸指導を勝手に始めない。現実の緊急事態が明らかになった場合は安全優先。
* 9/6松竹ライブ確定稿 comedy/sagi-denwa-2026-09-06-live.md を改変しない。今回のv8のセリフ本文も勝手に変えない。

### エンジニア・研究者として今から完了すべき仕事
A. 同じSkillがGrok/Muse/ChatGPTで動くように、それぞれ本当に使えるモデル・ツールの接続状況を調べる。使えないAPIは NOT_CONNECTED、実行してないモデルは NOT_RUN と記録。名前だけ挙げてベンチ結果を捏造しない。

B. comedy/benchmarks/taskset-v1.jsonl（第一声、観客ノイズ、アドリブ、現実緊急の例外、日本語大喜利、他の世界への転移）を複数モデルに同一条件で与え、実出力を response-schema.md に従うJSONLへ保存し、validate_run.py のhard-gateを実行。第一声の一致と深呼吸への逸脱は最重要の回帰テスト。

C. 公開研究の Oogiri-Master（大喜利理解の600問）、AAAI 2026の六次元大喜利生成評価、HumorBench（音声）など、目的が違うベンチを混ぜずに利用条件を確認し、同一モデル／同一Skillの比較を設計する。人間盲検が未実施なら人間の笑いスコアは NOT_MEASURED。

D. 毎時内部生成・評価、毎日比較・スキル改善、毎週舞台の再現性チェックの実装を設計／必要に応じ実装。権限内で最小の再現可能なループを1サイクル実際に動かし、run_id、モデル名、Skillのcommit SHA、応答、ハードゲート、コストと根拠をGitHubに記録。トリガーをデプロイしていなければ「稼働中」と言わない。

E. X・大喜利サイトの探索と応募はプラットフォームごとの規約を確認してから。XのAI自動返信botはXから事前の書面承認が必要。無差別リプ・類似連投・他用途のアカウント流用・CAPTCHA回避・ボット禁止サイトへの自動応募はしない。規約／専用アカウント／権限未確認なら下書きのみを作る。自動応募の結果は公式の投稿ID・URLを取得した時だけ「応募済み」。

F. GitHubに実装を保存する：別ブランチ→最小差分のPR→チェック→マージ→main再取得・ハッシュ確認。既存台本、歴史上演稿、他エージェントの変更を無断で破壊しない。失敗は直すかBLOCKEDで記録。

### できあがりの報告
日本語で、(1) 確認した正本SHA、(2) 実装・PR・マージのURL、(3) 実行したモデルと実測、(4) 第一声・観客音声・アドリブの再現性、(5) 外部APIと自動投稿の稼働・未稼働、(6) 次のSkill改善仮説を具体的に。質問や承認待ちで終わらず、権限がある内部作業は最後まで完了すること。舞台の上ではこの指示を読み上げず、役の人として喋ること。

## 担当割り（参謀 2026-11-22 14:5x JST、TEAM-FIRST）
| 仕事 | 担当 | 予備 | 結果の置き場 |
|---|---|---|---|
| A 接続状況調査 / B taskset-v1 複数モデル実行+hard-gate / D 最小ループ1サイクル / F PR→merge | Command Code（DeepSeek。Codexはquota切れ） | Devin → OpenCode | comedy/benchmarks/runs/ + comedy/handoffs/RESULT-2026-11-22.md |
| C 公開ベンチ（Oogiri-Master / AAAI2026六次元 / HumorBench）の利用条件と比較設計 | Command Code | Devin | comedy/research/PUBLIC-BENCHMARKS-2026-11-22.md |
| E-1 X上の大喜利（お題アカウント・拡散）調査と下書き | X Operator（@diceai0、下書きのみ。規約確認後に投稿） | 参謀 | anicca-ops marketing/X-QUEUE-diceai0.md |
| E-2 大喜利サイトの規約確認→登録・投稿（ボット可のサイトのみ） | New platform expansion loop（参謀のブラウザ枠） | Pickle | comedy/research/OOGIRI-SITES.md |
| AIアバターYouTube Shorts毎日 | Muse（YouTube担当） | Muse Relay | anicca-ops team-outbox/muse/ |
| 英語圏クライアントワーク用プラットフォーム | New platform expansion loop | Pickle | anicca-ops team/client-work/PLATFORMS.md |
| スキット（ダイス×AI）台本 | 既存の comedy/ 正本のみ。AIは台詞を勝手に変えない | — | comedy/ |
