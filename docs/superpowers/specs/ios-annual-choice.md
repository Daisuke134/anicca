# 年額の自動更新を止めた人への確認（試作）

長老の部屋で開いた本人だけに、続けるかを聞く。試作の確認前は画面、通知、分析 SDK、購入に接続しない。

- 対象商品と同じ契約の有料期間を確認できたときだけ判定する。試用、買い切り、支払いの問題、更新予定、状態不明を除く。現行年額は有効なまま更新を止めると SubscriptionInfo が pro / canceled になる。
- PracticeProgress で今日が通算の修行7日目なら一度だけ候補にする。初回に現状維持を選び、初回より後の日に期限まで30暦日以内ならもう一度だけ。期限以降は出さない。旧 annual は失効後だけ、現行 yearly.b の紹介を一度だけ出し、更新設定は案内しない。
- 表示を確定するまで回数を消費しない。端末内の利用者別の保存先に商品と期限ごとの状態を残す。表示時は renewal_shown、現行商品の回答時は renewal_answered をそれぞれ一度だけ記録する。answer は設定を見る on と現状維持の stop。日付、金額、契約識別子、修行記録はイベントに入れない。
- 設定を開いても契約変更、試用、有料開始、更新取引に数えない。成立は RevenueCat と Apple の記録で別に照合する。
- 接続時は対象権利を再確認し、実際の期限・価格・修行日数・座った分数を示す。価格が不明なら案内を見送る。画面表示時と回答時のイベントは既存の同意・計測経路に渡す。既存の更新予定者への事前通知は維持する。

## 端末内の判定を検証する

`apps/mobile/anicca-ios` で次を実行する。テスト専用の保存先で案内表示と回答のイベントを検査する。分析サービスの受信は別途確認する。

```sh
exe=$(mktemp -d)/annual
swiftc aniccaios/Models/SubscriptionInfo.swift aniccaios/V13/PracticeProgress.swift \
  aniccaios/V13/Elder/AnnualChoice.swift scripts/tests/AnnualChoiceTests.swift -o "$exe" && "$exe"
```
