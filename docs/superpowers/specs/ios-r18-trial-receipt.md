# R18 試用開始と試験専用ID

[担当引継ぎ](https://github.com/Daisuke134/anicca-ops/issues/5337#issuecomment-8180829767)。[支払い画面の仕様](https://github.com/Daisuke134/anicca-ops/blob/main/team/growth/app-1130/PAY-1130.md) に従い、#10466 の差分を韓国語追加後の画面へ適用する。配布担当が次版に取り込める個別のコミットにし、単独での配布や審査を行わない。

1. 年額Bのローカル無料期間をAppleの1週間と揃える。試用後の画面は実際の期限を使い、7言語で今日の表示を重複させず、通知予約が確認できた場合だけ通知を約束する。停止後の利用に関する4行目はApple試験で実際に確かめてから加える。
2. [失敗記録](https://github.com/Daisuke134/anicca/actions/runs/52162086147/job/161318406935) は Xcode の購入後に RevenueCat が匿名IDを拒否する。[Apple](https://developer.apple.com/documentation/storekit/testing-at-all-stages-of-development-with-xcode-and-the-sandbox) のローカル試験はApple Accountを必要としない。[RevenueCat](https://www.revenuecat.com/docs/projects/sandbox-access) は本番購入歴のあるアプリの Xcode StoreKit 2 取引に「Allowed App User IDs only」と対象IDの登録を要求する。
3. 試験担当が同じプロジェクトで許可済みの試験専用ID（`anicca-storekit-` とUUID）を GitHub Actions の非公開入力 `ANICCA_STOREKIT_TEST_USER_ID` に設定した場合に限り、手動で明示した `testTrialPurchaseShowsItsDays` から Debug シミュレータの初期化へ渡す。未設定・通常の顧客ID・実機・Releaseは購入前に拒否する。形式検査だけで登録済みとは判断しない。実際の認可はRevenueCatが行う。値を引数・ログ・成果物へ記録しない。価格だけの検査、実機、Release の本人認識は現状維持。共用プロジェクトの設定変更や他の利用者IDの転用はしない。
4. 合格には対象の試験で購入後ページ、ストアと同じ日付、停止後の期限内利用と失効を照合する。ソース検査の結果とは分ける。TestFlight実機用のApple Sandboxアカウントと、試験店舗の[月額履歴](https://github.com/Daisuke134/anicca-ops/pull/5335)をXcodeの許可済みIDの代用にしない。

## 1.15.10 の表示確認

[配布担当との分担](https://github.com/Daisuke134/anicca-ops/issues/5337#issuecomment-8181395094)に従い、main 26e914a9f に 942b42831 の iOS 一式と、R02 の6件（末尾 032b24699）、通知復帰2ファイル、R18 の3件、版指定を組み合わせる。比較用の枝から単独で統合・配布しない。

専用シミュレータでは prices だけを指定する。日英とも米国試験店舗で年額59.99ドル・月額14.99ドルの表示、年額の自動更新文と閉じるボタン、画面内に収まることを確認する。試験用アカウントや購入処理を使わず、実店舗の価格や課金成否には換算しない。
