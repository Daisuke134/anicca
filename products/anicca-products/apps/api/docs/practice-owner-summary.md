# 本人の実践集計

対象は既存の `/api/mobile/practice`。登録・ゲストとも認証した主体と有効な保存同意に限定する。学習許可と本人向け集計は独立。学習の条件は [README](../README.md#practice-training-revision) を参照。外部送信・全員の照会・新たな学習処理は追加しない。

## 入力

- work_kind は breath / body / feel / mind / kind / rest / just / sit / shared / walk / stand / beat / gong / fit / notice / stroll。先頭9種の完了だけを瞑想回数と連続日に含める。
- duration_s は0〜43,200の整数、completed は真偽値、reaction_ms は最大200件の整数（−5,000〜86,400,000）または null の配列。任意の response_opportunities は配列長以上、100,000以下。母数を省略したときは標本数と区別し未測定とする。時刻は recorded、is_backfill は false。
- 既存の本人専用 day は回答欄を維持する。学習ビューでは五戒の個別列は同じ型で null にし、守れた数と回答数を渡す。本人の集計は学習の設定に依存しない。

既存の POST /events に `work_session` を加える。実際の一回ごとに一つの event_id を生成し、同じセッションの再送・再同意で変えない。既存の日記イベントは日ごとの最終状態であり、入力訂正も含む。瞑想の実行回数には使わない。移行や日付のみのセッションは受け付けない。所要秒数、ワーク種別、完了フラグ、反応時間の配列を送る。負値は先押し、null は提示後の反応なし。日記の状態は変更しない。

## 出力

- personalization.days は local_day 昇順。meditation_seconds は日誌、timed_meditation_seconds と meditation_count は計時した瞑想完了分。good_deeds、awareness_count、awareness_seconds、precepts_kept、precepts_answered、nightly_review を併記する。nightly_review は当日消去後に完了記録があるかを示す。
- as_of は集計末日、meditation_streak_days は末日を含む連続日。current_7d と previous_7d は各期間の記録分だけを合計し、days_recorded と nightly_review_days を添える。
- response_times は14日分の work_kind ごとの集計。completed_count、completed_seconds、interrupted_count、interrupted_seconds を区別する。sample_count は標本数、measured_count は非負の件数、early_count は先押し数、missed_count は未反応数、mean_ms は非負の平均。response_opportunities は全対象で既知の場合だけ総数を返す。
- 既存 row_count はテスト行と消去行も含む受理件数。実践回数には換算しない。

GET /?day=YYYY-MM-DD の personalization は指定した端末現地日を末日とする。省略時は最新の実践記録日を使う。直近14日の日別集計、末日を含む7日とその直前7日の集計、末日から続く瞑想日数、ワークごとの反応を返す。記録がない日は補完しない。日記の瞑想秒数と実際に完了した計時秒数は別々に示す。未計測の気づき時間は null。五戒は守れた件数と回答件数だけを集計する。反応の平均は非負の実測値だけで求め、対象がなければ null とする。未完了の回数は完了と分ける。

## 検収

- 同じ日の訂正は置換し、遅れて届いた古い記録や移行履歴で新しい日記を上書きしない。日消去以前の情報と順序が不明な情報を除外する。新たに記録した分だけを再び集計する。
- テスト行は本人の集計や学習に混ぜない。別人・ゲスト・撤回・削除・再同意・重複・日付境界を隔離した PostgreSQL と実ルートで確認する。無効な入力は一括で拒否する。
- 実測した記録がない場合に回数や時間を推定で埋めない。集計は本人向けの判断材料に限定し、介入の効果や学習結果を表さない。
