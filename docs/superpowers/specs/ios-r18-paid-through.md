# 自動更新を止めた契約の利用期限と同期

更新を止めた有料プラン（`canceled`）と試用（`trialing` かつ `willRenew == false`）は、保存した契約を読み直した場合も `plan == .pro` で `currentPeriodEnd` が現在より未来の間だけ利用できる。期限と同時かそれ以降、期限不明、無料、失効は利用できない。`isEntitled` と `isActiveSubscriber` はこの範囲で一致し、`shouldShowPaywall` はその逆になる。更新継続中、買い切り、請求猶予の判定は維持する。

## 通知と再取得

[RevenueCatの登録時通知](https://github.com/RevenueCat/purchases-ios/blob/629a56ecef190469914b8f0914bf0446363eb09f/Sources/Purchasing/Purchases/Purchases.swift#L92-L115)と[変更通知](https://github.com/RevenueCat/purchases-ios/blob/629a56ecef190469914b8f0914bf0446363eb09f/Sources/Identity/CustomerInfoManager.swift#L334-L362)は一つのデリゲートで受ける。別のストリームで二重に書き込まない。アプリの利用者またはRevenueCatの利用者が切り替わった後に、前の人の通知・領収書同期・購入の結果から保存や送信を始めない。

課金画面を開く前の再取得中に新しい契約情報を受け取ったら、呼び出し元はその時点の保存値で判断する。利用量だけの変化は再取得を妨げない。

## 通信と保存

同じ人の同じ購入結果が画面から保存し直されても、領収書とサーバーの同期は維持する。[契約参照API](../../../products/anicca-products/apps/api/src/services/subscriptionStore.js)が返すのはプラン・状態・期限だけ。月次利用量のための追加GETを行わない。保存している利用量は、アプリのセッション、RevenueCatの利用者、プラン、商品、契約期間が一致しているときだけ、再通知・再取得・通信失敗を経ても保つ。利用者の照合情報はメモリ内で扱い、新たに永続化しない。端末の再起動等で本人を確認できない履歴は新しい契約に移さない。

既存のSwift試験で期限前後、無料と有料の切り替え、利用者の切り替え、同一期間と別期間を確認する。端末キャッシュの試験とAppleでの実契約の確認は分ける。

## 起動時の計測

V13の回答、通知の選択、実践の提案、料金画面の表示、商品読込、価格表示、商品選択、購入要求・中止・開始・結果、導入中の購入、試用開始、復元開始・結果は、起動時のストア判定中に既存のメモリ内キューで待つ。発生時刻と順序を保ち、判定した環境とテスト履歴で一度だけ送信処理に渡す。判定不能を本番扱いしない。

同意条件、送信項目、全体で先着32件の上限、上限超過時の即時処理、利用者切り替え前の解放は変えない。過去分の再送や端末への新たな保存は行わない。

## 購入時に照合する権限

[RevenueCatのガイド](https://www.revenuecat.com/docs/customers/customer-info)に合わせ、署名時に照合した設定の権限だけを使う。別の有効権限で代用しない。SDKが有効と返し、[期限を持たない通常の付与](https://github.com/RevenueCat/purchases-ios/blob/629a56ecef190469914b8f0914bf0446363eb09f/Sources/Purchasing/EntitlementInfo.swift#L138-L143)は、買い切り商品・同じ商品の非サブスク取引・プロモーションの付与と判断できる場合に限り有効にする。月額・年額の停止済み契約で単に期限が欠けた場合には利用を延長しない。端末に残る期限不明の解約・停止済み試用には適用しない。

V13の初回案内と有料画面を開く直前に同じ権限を再照合し、取得失敗時にはその時点の保存値を使う。有効な人には購入の案内を出さない。購入操作でも権限と利用者を照合し、再取得中の利用者交替、重複購入、対象外の権限による購入成功表示を防ぐ。購入と復元の成否は開始時と同じ利用者にだけ返す。復元時も通常の契約判定を使う。通常購入と復元、継続の提案では、処理を開始してから結果を受け取るまで親の閉じるボタンとスワイプで閉じる操作を無効にする。

[RevenueCatの環境別の権限](https://github.com/RevenueCat/purchases-ios/blob/629a56ecef190469914b8f0914bf0446363eb09f/Sources/Purchasing/EntitlementInfo.swift#L333-L351) と[同一商品の請求猶予期限](https://github.com/RevenueCat/purchases-ios/blob/629a56ecef190469914b8f0914bf0446363eb09f/Sources/Identity/SubscriptionInfo.swift#L36-L50)を使う。別環境でだけ有効な購入を反映しない。現在の環境で権限が有効で、同じ環境の猶予期限が通常の期限より延びていれば、その日まで利用できる。購入計測、復元、利用可否は同じ判定を使う。遅れて届くSDK通知は[現在の利用者のキャッシュ](https://github.com/RevenueCat/purchases-ios/blob/629a56ecef190469914b8f0914bf0446363eb09f/Sources/Purchasing/Purchases/Purchases.swift#L1237-L1239) と一致した場合だけ保存と通知を更新する。

通常購入と継続の提案は同じ成功条件を使う。購入した商品と対象権限が一致して有効であることを確かめ、未確認なら購入成功・試用開始・広告向けの成果を送らず、再購入を促さない。新しい取引IDが無いときや重複時にも新規の成果を送らない。有効な権限での利用は計測の重複防止から独立させる。試用と課金は別に集計し、売上はストアとRevenueCatで照合する。
