# 自動更新を止めた契約の利用期限

[確認した差](https://github.com/Daisuke134/anicca-ops/issues/5337#issuecomment-8181170581)。SubscriptionManager は RevenueCat が有効と返した年額などを plan=pro とし、更新オフの有料は status=canceled、試用は status=trialing と willRenew=false で保存する。AppState は起動時に前回の値を読み、ChatView は isEntitled で利用可否を判定する。ElderPath の深い実践ではさらに期限を確認する。

停止済みの有料期間と試用に限り、plan=pro かつ currentPeriodEnd が現在より未来なら利用できる。期限と同時かそれ以降、期限不明、無料、失効は許可しない。isEntitled と isActiveSubscriber はこの範囲で同じ答えを返し、shouldShowPaywall はその逆になる。更新継続中、買い切り、正規の請求猶予は既存の判定を維持する。期限を延ばす処理や端末からの権利付与を加えない。

既存の Swift 試験に期限前後のケースを加える。端末のキャッシュに対する単体検証と実際の Apple 試用・停止後の検証を区別する。配布は既存の一括配布担当が行う。
