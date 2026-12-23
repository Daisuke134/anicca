# iOS 撮影の終了判定

## GitHub の実行環境

[未署名ビルド・単体試験](https://github.com/Daisuke134/anicca/actions/runs/51053828153)の両方が実行前に取り消されたため、これらと診断用の撮影は [標準 macOS 15 Intel](https://github.com/actions/runner-images/blob/main/images/macos/macos-15-Readme.md) を使う。SwiftPM キャッシュを実行機のアーキテクチャごとに分け、署名・配布経路、対象スキームと試験対象を維持する。GitHub で実機向けの未署名ビルド成功とシミュレーターの単体試験結果を確認し、撮影の成否は画像と終了コードで別に判定する。

## 通常の初回チャットを掲載候補にする

掲載用チャットでは、送信した質問を端末に表示してから返信要素を45秒待つ。期限内に返信がなければ、警告、再送案内、入力中、利用上限、見守り表示、その他を別々の失敗行で区別する。画面の状態だけを示し、通信の成否や無言の理由は推定しない。質問や画面の文面を診断に含めず、再送・追加撮影・待機延長は行わない。

[日本語の診断撮影](https://github.com/Daisuke134/anicca/actions/runs/51081306547)は最初のボタンを確認できず、最終画像に Apple Account のサインインが重なった。この1件から実機でも起きるとは断定できない。旧順の長い診断用問診・課金画面・面談は通常の初回体験に含まれない。掲載用は[成功した通常タップ検査](https://github.com/Daisuke134/anicca/actions/runs/51075606229)の Release と OnboardingTap プランを使い、歓迎画面から同意確認を経て直接チャットに入る。従来の診断・録画と通常タップ4試験は独立に維持する。

現行の手動撮影で `store_chat=true`、`paywall_mock=no`、`main` だけを受け付ける。通常タップ検査と同じ標準 macOS 15 で1回だけテスト用にビルドする。[日本語の撮影](https://github.com/Daisuke134/anicca/actions/runs/51104546696) は成功した一方、[残り5言語の初回](https://github.com/Daisuke134/anicca/actions/runs/51111324800/attempts/1) は [GitHubのARM64容量不足](https://github.com/actions/runner-images/issues/15291) により実行機ゼロ・ステップ未開始で終了した。手動撮影で同じ問題が再発したときは、未実行と重複なしを確認し、同じアプリの未取得分だけ `store_intel=true` で[標準 Intel 機](https://github.com/actions/runner-images/blob/main/images/macos/macos-15-Readme.md)へ切り替えられる。選べる実行機はこの2種類だけとし、自動再試行や同時送信をしない。既存の非公開設定がなければ停止する。既存テストプランの StoreKit 設定は課金の検証に使わない。初回の試験は日本語。成功後は `remaining` で残り5言語、または `lang=en,es,fr` のように未取得分だけを1ジョブで順に撮影する。言語は既存6種に限り、重複・空欄・不正な値はビルド前に拒否する。指定言語ごとに新規 iPhone 15 Pro Max シミュレーターを用意し、失敗を記録して次の言語へ進み、一つでも失敗したらジョブを失敗とする。送信の自動再試行はしない。

[5言語の再実行](https://github.com/Daisuke134/anicca/actions/runs/51111324800/attempts/2)ではドイツ語とブラジルポルトガル語が通り、英語・スペイン語・フランス語は試験名だけが残った。言語別の撮影失敗時は、対象言語、固定の工程名、終了値を示す。試験のパイプラインは xcodebuild、xcbeautify、行抽出の各終了値を残す。[xcbeautify の GitHub Actions 出力](https://github.com/cpisciotta/xcbeautify/blob/b54d5a5359e3ff744293e3d749b122afe3b2d145/README.md#L58-L85) から `ScreenshotTests.swift` の失敗行を抽出できる場合のみ行番号を併記する。質問・応答・端末情報・失敗本文や生ログは公開しない。整形後も試験失敗を保持し、不合格言語の画像を掲載用に取り出さない。

[Intel撮影](https://github.com/Daisuke134/anicca/actions/runs/51138305365/job/157926931239)でスペイン語とフランス語は通り、英語は最初のボタン操作で止まった。[ドイツ語](https://github.com/Daisuke134/anicca/actions/runs/51217105880)は押下可否の照会、[スペイン語](https://github.com/Daisuke134/anicca/actions/runs/51217105802)はタップで止まった。どちらも原因は未確定。掲載試験は [通常タップ試験の準備判定](https://github.com/Daisuke134/anicca/blob/3afdf553f9c29fd7eb14dbb39332f8a322205d6b/apps/mobile/anicca-ios/aniccaiosUITests/OnboardingTapE2ETests.swift#L211-L231) と [OpenClaw のチャット試験](https://github.com/openclaw/openclaw/blob/d614c372bb2576e51c9836573624012222cec6eb/apps/ios/UITests/ChatCatalogUITests.swift#L207-L212) を参考に、初回ボタンの出現を最長30秒待つ。システム警告、アプリ内警告、ボタン不在、空または画面外の枠は別々の失敗行で区別する。存在・有効・[押下可能](https://developer.apple.com/documentation/xcuiautomation/xcuielement/ishittable)を一つの条件として最長30秒待ち、ボタンの中央を1回だけ押して同意画面を確認する。警告には応答せず、診断用の画面や文面は記録しない。

[Firebase の指定方法](https://github.com/firebase/firebase-ios-sdk/blob/e832d7c23190c9872843169b374c81826f5783cf/scripts/build.sh#L454-L457)で XCTest に言語を渡す。ゲストの初期画面、架空の質問を1回だけ送って実際に新しい空でない返信が1件あること、オフラインや再試行表示がないことを確認する。公開用の Release では初期画面と返信画面の撮影時に電話ボタンがないことを確認する。撮影後にメニューを開閉し、ギフトから成長画面へ移動できることを確かめる。Maestro の Gate 06 も返信後に電話ボタンがなく、メニューとギフトが見えることを検査する。研究参加、購入、Apple サインイン、マイクの使用、発信は行わない。

[fastlane の結果取得](https://github.com/fastlane/fastlane/blob/f07ea36d748f66d33f1d30be0b06d260e6ebfc9f/snapshot/lib/snapshot/collector.rb#L35-L44)と同じく、xcresulttool で書き出した添付一覧から名前で2枚を選ぶ。既存の試験件数検査を通過し、各1枚、PNG、原寸1290×2796の場合だけ保存する。ログ、認証情報、テスト結果一式は掲載用の成果物から除く。掲載前に原寸のまま表示、言語、内容、アラート不在を確認する。シミュレーターの結果と TestFlight 実機の音声検証、審査、一般公開は区別する。

## 診断用のチャット撮影と「振り返り」タブ

[Maestro の診断実行](https://github.com/Daisuke134/anicca/actions/runs/51287257467) は Apple サインインの警告で止まった。専用ブランチ `work/r02-xcpractice-1822-1223` の手動実行で `lang=practice-ja`、`store_chat=false`、`paywall_mock=no` を指定し、通常の Release と OnboardingTap の新規日本語ゲストで検証する。初回チャットで送信せずに `v13-tab-2` をタップし、五戒の上部と、上へスワイプした後の善行・瞑想の下部を撮る。値は変更せず、認証・購入は行わない。[初回テスト](https://github.com/Daisuke134/anicca/actions/runs/51297937211/job/158465374348)は歓迎画面でシステム警告を検出した。診断専用の新規シミュレーターでだけ、Maestro の画像で確認した Apple Account サインインまたは App Store サインインの見出しが日英の許可リストに完全一致したときに限り、警告内の「キャンセル」または「Cancel」を一度だけ押す。未知の警告、再表示、閉じられない場合は失敗行だけを返し、画面や警告文を出力しない。試験1件の成功と原寸 PNG の検査後、専用成果物に SHA と `practice-precepts.png`、`practice-counters.png` だけを取り出す。掲載用の画像と混ぜず、表示内容は画像で確認する。

[振り返り撮影](https://github.com/Daisuke134/anicca/actions/runs/51308996758/job/158502968091)は撮影と原寸検査を通過し、GitHub の CreateArtifact がタイムアウトした。撮影成功後、最初の保存に失敗した場合だけ同じ実行機から同じ2枚と `source.txt` を末尾 `-retry` の別名で一度保存する。再撮影は行わない。初回成功時は追加保存せず、撮影失敗または保存が両方失敗した場合はジョブを失敗とする。

診断用の通知案内では全6言語でオンにするボタンと「あとで」を確認し、画像を残したら「あとで」を一度だけ押して年齢選択に進む。アプリから通知許可を求めず、OSの許可ダイアログの表示言語に依存しない。通知許可の検証はこの撮影の対象外。

[撮影 50724185068](https://github.com/Daisuke134/anicca/actions/runs/50724185068) の旧入力欄待ちを廃止する。初回チャットから質問や面談をせずに葉のタブ「振り返り」を開く。日付と五戒の上部、善行の回数と瞑想の分数が読める下部を別々に撮る。値は入力しない。上に戻り、画面内の「チャットに戻る」で同じチャットを開く。撮影は診断用で、実践の証拠やストアへの掲載に含めない。

全6言語で架空名 Sora を使用し、歓迎文の検査を言語に合わせて保つ。公式 Maestro 2.14.0 の ZIP は既存の iOS ビルドと同じ SHA-256 で照合する。診断経路で日英の掲載候補とする場合も実設定・`paywall_mock=no` で全行程が成功した場合の `15-chat-landing` と `16b-chat-reply` に絞る。後者は初回送信後の新しい非空返信1件を確認した画像。送信中の画像、診断用の導入画面、ログ、動画は掲載しない。生成返信の個人情報・未提供の通話への誘導は公開前に別途確認する。

[anicca-ops #1818](https://github.com/Daisuke134/anicca-ops/issues/1818) の撮影ジョブを修正する。Maestro の終了コードをジョブに返し、途中で失敗した場合も動画を閉じ、架空利用者の画面・録画・設定種別・実行元コミットと終了コードだけを保存する。公開リポジトリの成果物に生のビルドログ・診断ファイルを含めない。

撮影には新規の iPhone 15 Pro Max シミュレーターを使う。既存の6言語の掲載枠は APP_IPHONE_67 で、[Apple の指定](https://developer.apple.com/help/app-store-connect/reference/app-information/screenshot-specifications/)にある縦1290×2796を使用する。2枚の候補は原寸で検査し、欠落や寸法違いは失敗とする。通話入口がある診断版に限り、架空利用者がチャットで実返信を受けたら、通話ボタンから未サインイン時の案内を開く。発信ボタンがなく、案内を閉じてチャットに戻れることを確認する。サインイン、通話への同意、マイク操作、発信はしない。この画面は掲載画像や実通話の証拠に含めない。

同じシェル手順で Maestro の終了コードが 0 と非ゼロの場合を試し、ジョブの終了判定と保存物を確認する。撮影アーティファクトは [#1758](https://github.com/Daisuke134/anicca-ops/issues/1758) の審査候補を照合する資料として扱う。

面談はチャットの「＋」から開く。旧バナーの位置へのスワイプは行わず、メニューの表示と面談の開始を識別子で確認する。面談の完了、チャット、声かけ設定、面談タブと紹介タブの検証を続ける。途中で失敗した場合はその結果を残す。

## 掲載用チャットのオフライン検査

[Firebase の Ubuntu での事前検査](https://github.com/firebase/firebase-ios-sdk/blob/e832d7c23190c9872843169b374c81826f5783cf/.github/workflows/infra.spec_testing.yml)を参考に、Security Scan の既存 Ubuntu ジョブで掲載用チャット3件と撮影の言語・成果物4件を別々に実行する。どちらかの試験ファイルがなくなる、空になる、または抽出処理が欠けると失敗する。

main 向け PR では [GitHub の paths 除外規則](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#onpushpull_requestpull_request_targetpathspaths-ignore)を使い、iOS 配下の変更が scripts/tests/test_chat_shots.py と scripts/export-chat-shots.py の一方または両方だけなら Mac のビルドと単体試験を起動しない。他の iOS ファイルやビルド用ワークフローを含む場合は両方を実行する。手動実行、push、Security Scan のネイティブ試験の判定は維持する。
