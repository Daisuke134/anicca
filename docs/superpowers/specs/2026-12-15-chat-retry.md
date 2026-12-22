# R-02　返信待ちと再送

12月15日 0時43分 JST の中継ログで上流の DNS タイムアウトを確認。新経路のゲスト認証は成功し、チャットは約8秒で503。待機を20秒以内で解除する契約を維持する。

* 中継が再送不可と明示した5xxでは自動再送しない。切断など処理済みか不明の通信失敗でも同じ。画面の再送ボタンで、同じ発言を手動で再試行できる。
* 送信前のDNS失敗など明示的に安全な5xxは、残り時間を確保して最大1回だけ自動再試行する。5秒以上待った5xxには二度目の待機を足さない。
* 401のトークン更新、意図した沈黙、代替応答を通常返信と数えない契約を維持。クイック返信を連打しても二重に送らない。
* URLProtocolで回数・結果・再送後の状態を検証。両中継、署名した配布版、実機の確認は別に行う。

### JSON flags at the relay boundary

A generated turn in chat requires a literal JSON boolean true for simulated. If provided, degraded and retryable must also be JSON booleans. A malformed degraded field fails decoding. Only a literal retryable true permits one automatic retry of a 5xx within five seconds. Empty responses and missing or malformed flags cannot prove that the request was not processed. Leave those turns available for manual retry.

## 認証の再試行

会員のメッセージ・面談内容を401や一時障害のあとにゲストとして送らない。チャット、面談保存・読戻しの開始時にアカウント種別と識別子を固定する。認証中や別の主体へ移行した場合、保留中の再送を中止し、遅れて届いた返答を使用しない。会員の401は既存の会員用更新処理で一度だけ更新し、新しいトークンを取得できなければ失敗を表示する。端末ゲストだけ従来の匿名更新を使う。更新中にアカウントまたは保存済みの更新資格が変わったら資格を上書きしない。チャットの待ち時間上限は維持する。

## 本人が返答を不要と明示した場合

通常の文字チャット（`intervention_channel=chat`）に限り、リクエスト本文のトップレベルで `supports_explicit_pass: true` を通知する。認証後の HTTP 200 が `{"simulated":false,"choice":"pass","backend":"request","reply":""}` の4項目だけなら、返答不要の意思に従い `.silence(nil)` とする。研究用の証跡を作らず、返信や失敗として数えず、再送しない。数値の0、空白の返答、証跡などの追加項目は認めない。旧中継が返すシミュレーションの結果は従来の判定を維持する。
