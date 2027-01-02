# 実践セッションの反応記録

[既存の実践同期](2027-01-02-practice-events-server-sync.md)を使う。実際に開始した単独・共有の瞑想とワークは、自然終了・途中終了・画面を離れた時のいずれも、ElderRecord.endSitting が開始時の所有者・世代を検証できた一度だけ work_session を積む。共有は参加者の確認も必要。開始時のセッション UUID を event_id とし、再送・再起動で変えない。単なる日誌編集と移行は対象外。日誌の集計値とセッション秒数を加算しない。

- 記録を許可した同一の保存セッションに限る。学習は開始から終了まで同じ許可版の場合のみ。撤回・消去・再送は既存の本人別キューを使う。
- started_at は開始時刻、local_day はその現地日付。time_source は recorded、is_backfill は false。duration_s は休止を除く実測秒数（0〜43200）。completed は完了の真偽。共有の固定時間を途中で止めた場合は、30秒以上で参加が認められても完了には数えない。日ごとの時間・善行・気づき、五戒の各値は null。
- work_kind は breath/body/feel/mind/kind/rest/just/sit/shared/walk/stand/beat/gong/fit/notice/stroll。共有は shared。継続で新しいセッションが始まれば追加分だけを記録する。
- reaction_ms は判定済みの合図順で先頭200個まで。負の先押しを含め -5000〜86400000 ミリ秒、無応答は null。response_opportunities は省略前の判定数（0〜100000）。音は ElderBeats.finish 後の speeds、鐘は ElderNotices の合図後7秒未満の最初の応答。未提示・判定を待たずに中断した合図、自発タップは除く。単独・共有の途中の鐘はタップがなくても経過分を数える。
- 検証は実装のSwiftを隔離実行し、再送時の識別子、許可の変更、反応列の順序と上限、終了時の呼び元を確認する。実ユーザーの記録、公開設定、配信には触れない。
