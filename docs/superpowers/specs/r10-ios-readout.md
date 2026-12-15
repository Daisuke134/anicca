# R-10 で iOS の送信先を集計する

## 判定対象

/manager/decision-records は MANAGER_STORE_PATH に .decision-records.jsonl を付けたファイルに記録する。/v1/decisions の MANAGER_DECISION_JOURNAL とは区別する。CLI は両方の設定がある場合、指定なしでは停止する。--ios は前者を必須とし、--journal PATH は指定したファイルだけを読む。どちらか一方だけ設定した場合に限り自動で選ぶ。

記録の欠落、読み取りエラー、破損、v2 判断行が一件もない場合は終了コード 2。標準出力に件数を出さず、個人、ファイルパス、本文をエラーに含めない。撤回や合成の除外で対象が 0 件になる場合とは区別する。従来のライブラリ利用者と受信 API の初回書き込み前の挙動は維持する。

## 読み方

製品サービスと同じ設定とデータボリュームで実行する。集計以外の個票を持ち出さない。

    python3 -m models.manager.product.consented_record_count --ios

source は参照先の種類。各面の件数、人数、両群の観測済み、保留、欠測、配信不一致と矛盾を読む。本人の撤回は全ケースに適用。passes は件数のみを表す。アプリの版、実機由来、永続化、本人の継続性、改善効果を証明しない。50 件と 100 件の到達時に別途監査する。

## 削除中の記録を集計に入れない

集計と学習用の抽出で同じスナップショットを使う。配備用サービスの .lock があればその共有ロックを先に、続けて従来の追記用ファイルの共有ロックを取る。競合時は待たずに停止する。新規ファイルを作らない。通常ファイル以外、別名のリンク、読み取り中の差し替え、途中でのロックファイル出現も停止条件とする。

.repair-pending がある間、または削除済みの印がある人の行が残っている場合、CLI は終了コード 2 で件数を一切返さない。復旧処理は書き込み側のみが行う。復旧後に他の人の有効な判断だけが残れば、その人数と件数を返す。強制終了を含む合成記録の試験で、読み取りがファイルを変更しないことを確認する。

同じキーが二重にある JSON、末尾改行のない書きかけの行、空白で本人の照合が変わる行も判定を保留する。受信側と集計側で同じ人や同意を別の意味に解釈しないため。

## 割付後の自己評価と配信後の自己評価

- `participant_benefit` は割付時点から集計時刻または 30 分後の早い方までの、本人による最後の有効な評価。両端を含む。送信群の未達と配信前の回答も保持する。無作為割付に基づく比較（ITT）では送信群を配信成功例に絞らない。`no_send` も割付時点から測る。
- `delivery_confirmed` は送信群で期間内に同じ判断に紐づく `shown` または `notification_delivered` がある場合だけ真とする。`post_exposure_benefit` は初回の配信確認と同時刻以降に限った最後の有効な評価。秒単位の同時刻は順序の確証がないため、同時刻を含むことを明記する。配信や評価が欠けた場合、配信前だけの回答、対照群は null。0 点は観測済み。到着順に依存せずイベント時刻で判定し、欠落・不正な時刻では集計を停止する。
- CLI の `followup_by_arm` では従来の割付別回答数と別に `delivery_confirmed` と `post_exposure_benefit_observed` を数える。集計 API では従来の `real_*` と閾値を送信割付ベースで維持し、配信確認件数、配信後の回答件数、そのうち 0.6 点以上の件数を別に返す。配信確認は本人が読んだ証明にはならず、回答者の記述統計から苦しみの軽減や因果効果は判定できない。
- 合成ジャーナルで逆順、同時刻、時刻不明、期限境界、配信 ID 不一致、同意撤回を検証する。元の記録は変更しない。

The strict reader must accept the relay's exact UUIDv4 case and delivery
identifiers for V13 chat, morning and evening reminders, including digit-only
middle groups. A valid withdrawal must still exclude the owner's cases.
Keep normal PII validation for every other value, including similar prefixes,
non-v4 IDs, malformed variants and nested metadata.
