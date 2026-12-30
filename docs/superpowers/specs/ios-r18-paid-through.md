# 自動更新を止めた契約の利用期限と同期

更新を止めた有料プラン（`canceled`）と試用（`trialing` かつ `willRenew == false`）は、保存した契約を読み直した場合も `plan == .pro` で `currentPeriodEnd` が現在より未来の間だけ利用できる。期限と同時かそれ以降、期限不明、無料、失効は利用できない。`isEntitled` と `isActiveSubscriber` はこの範囲で一致し、`shouldShowPaywall` はその逆になる。更新継続中、買い切り、請求猶予の判定は維持する。

## 通知と再取得

[RevenueCatの登録時通知](https://github.com/RevenueCat/purchases-ios/blob/629a56ecef190469914b8f0914bf0446363eb09f/Sources/Purchasing/Purchases/Purchases.swift#L92-L115)と[変更通知](https://github.com/RevenueCat/purchases-ios/blob/629a56ecef190469914b8f0914bf0446363eb09f/Sources/Identity/CustomerInfoManager.swift#L334-L362)は一つのデリゲートで受ける。別のストリームで二重に書き込まない。アプリの利用者またはRevenueCatの利用者が切り替わった後に、前の人の通知・領収書同期・購入の結果から保存や送信を始めない。

課金画面を開く前の再取得中に新しい契約情報を受け取ったら、呼び出し元はその時点の保存値で判断する。利用量だけの変化は再取得を妨げない。

## 通信と保存

同じ人の同じ購入結果が画面から保存し直されても、領収書とサーバーの同期は維持する。[契約参照API](../../../products/anicca-products/apps/api/src/services/subscriptionStore.js)が返すのはプラン・状態・期限だけ。月次利用量のための追加GETを行わない。保存している利用量は、アプリのセッション、RevenueCatの利用者、プラン、商品、契約期間が一致しているときだけ、再通知・再取得・通信失敗を経ても保つ。利用者の照合情報はメモリ内で扱い、新たに永続化しない。端末の再起動等で本人を確認できない履歴は新しい契約に移さない。

既存のSwift試験で期限前後、無料と有料の切り替え、利用者の切り替え、同一期間と別期間を確認する。端末キャッシュの試験とAppleでの実契約の確認は分ける。
