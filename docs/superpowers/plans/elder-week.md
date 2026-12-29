# 端末と長老で七日分の法話を受け渡す計画

> 担当者は superpowers:subagent-driven-development か superpowers:executing-plans で進める。各項目の検証結果は担当の記録に残す。

**目標**　過去7暦日から作った要求が、実際に端末で使える7話になって返るところまでを、架空の履歴で確かめる。

**構成**　日次版から独立した検査に続き、Manager と iOS の既存の入口に接続する。実際の Swift の出力を Python で読んで、同じ応答を Swift に戻す。配布経路と実費・実践の判定は[仕様](../specs/elder-week.md)を参照する。

**技術**　Python の標準ライブラリ、Swift Foundation、既存の XCTest 不要の試験方式。

**仕様**　`docs/superpowers/specs/elder-week.md`

## Global Constraints

- 開発用のサンプルはすべて架空。検証では実モデル呼出、利用者への送信、新たな依存、本番DB変更、配布、研究送信を含めない。
- 対応言語は ja en es fr de pt-BR。worry は work words future blame sleep none。IDは `ElderPath.sermons` の14話。本文、個別の戒、識別子、未来・当日の実践は入力に含めない。
- `week` は7日分を古い順に置き、観測のない日は null。一部欠測の日も minutes は0〜1440の整数、deed は0か1、kept は0〜5の整数、不明な項目は null。0と不明を区別する。
- 本番には触れない。担当を分けて既存のファイルを上書きしない。テストの失敗→最小の実装→再実行→差分確認→指定ファイルのみコミットし、同じ作業ブランチへ反映して照合。

## Review Focus

1. 週の途中や末日に記録がなければ位置を詰めない。今朝の記録が先週に入らない。
2. 真偽値、浮動小数、知らない鍵、範囲外、全日欠測とつらい日はモデルに渡さない。
3. 8話、重複、未収録ID、生成した本文や余分な項目は表示しない。
4. 夏時間・年越しをまたいでも7暦日だけ使い、着信時の日付違いは拒む。
5. 言語変更や当日の声がない時は端末に戻す。日本語以外の5言語でも同じ契約を守る。

---

### Task 1: Manager で七日分の記録を受け、7話の符号だけを返す

**担当**　新規 `models/manager/product/elder_week.py` と `models/manager/product/tests/test_elder_week.py`。既存の日次版を編集しない。

- [x] `python3 -B -m unittest models.manager.product.tests.test_elder_week` で先に失敗を確認する。下の入出力の例と全対象言語、欠測、範囲、余分な鍵、誤った型を含める。
- [x] `week_prompt(body: dict) -> str` は仕様どおり5鍵（language, worry, hard=false, utc_offset=整数分−840〜840, week）を厳密に調べる。各有効日は3鍵のみで全欄不明は拒否。各無効値は ValueError。指示には古い順・不明を補わない意味、日々の記録と悩みを次の選択に反映する方法、14話と主題の短い対応、7つの重複しないIDだけを返す契約を含める。話の主題は `apps/mobile/anicca-ios/aniccaios/V13/Elder/elder-script.json` の日本語を確認して要約する。関係のない時差・日付・日記を含めない。
- [x] `week_reply(text: str, *, start: str, language: str) -> dict` は応答全体が `{"sermons":[...]}` のみで、文字列7件、既存の14話内、重複なしの時だけ受ける。同名キーの重複も拒否し、日付を厳密な西暦YYYY-MM-DD、言語を許可した6つに限る。不正は ValueError。成功時に `{"start":start,"language":language,"sermons":[...]}` を返す。日付はサーバーが現地日計算後に与える。実際の呼出や日次版の編集はこの段階には含めない。
- [x] 欠測に0を入れない、時差だけ変えても指示が同じ、異なる履歴なら指示が変わる、余分な応答・型・不正な日付・未知のIDを返さないことを確かめる。日次の試験も同時に実行し、2ファイルだけ反映する。

### Task 2: iOS で昨日までを取り出し、当日の法話を選ぶ

**担当**　新規 `apps/mobile/anicca-ios/aniccaios/V13/Elder/ElderWeek.swift` と `apps/mobile/anicca-ios/scripts/tests/test_elder_week.py`。日付処理と入出力を Foundation だけで確認できるようにする。

- [x] Swiftを実行するPython試験で、当日を含めない7日、途中の日の欠測、年越し、実践あり・不明の区別、全問完答だけの集計、本人が断った場合、手動・つらい日の除外、期限、言語切替、欠損した声、改変された応答を先に落とす。
- [x] `ElderWeek` を値型で実装。入力は現地日（YYYY-MM-DD）、対応言語、悩み、時差、本人が同意し自動・非つらい日であること、日付から minutes・deeds・precepts を取り出せる関数。前日のさらに6日前から昨日まで、日付ごとに呼び出し、3鍵の記録又は明示的な null とする。答えのキーが0〜4の5件そろう日だけ kept を数え、0件も確かめられる場合だけ0。出力は Task 1 の5鍵の要求JSON。既存型の複製や画面・UserDefaults・通信を含めない。
- [x] 同じ現地日と言語でのみ受け取れる7話の応答から、当日が開始日〜6日後か、同意や自動の条件が続き、その日の法話の全音声を使えるかを確認し、合わなければ nil を返す。14話は既存 `ElderPath.sermons` を引数として渡す。日付はグレゴリオ暦で厳密に調べ、時差や夏時間に左右されない。応答は型・数・未知の鍵・ID・重複を検査する。アプリで保存し直しても同等の検証を行う。
- [x] `python3 -B -m unittest discover -s apps/mobile/anicca-ios/scripts/tests -p test_elder_week.py` で実際の Swift → Task 1 の両関数（仮のモデル出力）→ Swift の往復を確認。Python の検査はサーバー用テストに残し、iOS用試験をリポジトリ単体でも動かせるようにする。サーバー側14話が端末と揃うことを検証。2ファイルだけ反映。

### Task 3: 予約から本人消去まで同じAPIで扱う

対象は models/manager/product/elder_plan.py と tests/test_elder_week.py。既存の認証、取り消し、日次利用上限を共用する。

- [x] 時差を変えた同じ瞬間の日次から週次への切り替えを再現し、日次に元の時差がない時は全時差で日が改まるまで移行を待つ。日次の元の保存形式を変えない。
- [x] 時刻固定の一時DBで、同じ日と7日内の二重予約、日次との両順の衝突、時差変更、初日の応答再取得、翌日以降の拒否、失敗時の再課金、他人との分離、時刻をまたいだ返答、撤回と予約消失、上限、未知データ・ハード日を先に検査する。
- [x] `week` の有無で要求を分ける。許された週次の入力だけを既存の `ElderPlanner.ask` に一度渡し `week_reply` の返答を保存する。旧日次と週次の返答を混ぜない。費用計測は実際の配備側にあるため、この作業では新しい費用ログやDB表を作らない。
- [x] `python3 -B -m unittest models.manager.product.tests.test_elder_week models.manager.product.tests.test_elder_plan` で確認。既存APIで同意済み・消去済み・別人各々の架空往復も確認。

### Task 4: iOSで受け取った提案と本人の行動を照合する

- [x] 4a `Elder/ElderWeekPractice.swift` と `scripts/tests/test_elder_week_practice.py` で、初回表示、当日の実践、訂正、選択元別の日数を端末だけで計算する。表示前・30秒未満・手動・旧日次・混在・無回答・日またぎを区別し、読み戻す。
- [x] 4b `ElderRecord.swift` と `ChatClient.swift` の既存経路で、送信・401後の再送・採用の各段階に本人、保存世代、lots、lotRevision、当日、言語、端末の設定を照合する。保存・通信失敗時に同じ判断で追加の生成を行わない。解除後と保存拒否を合成で試す。
- [x] 4c `OnboardingState.swift` と `ElderRoomView.swift` の自動選択にだけ接続する。本人の手動選択、再読、通知、つらい日を守り、法話と結びの戒の録音まで確認。前景の初表示と実践の保存を照合し、録音不足や未開示時には既存の機能を保つ。週を設定し直したときも日次と週次の承諾を混同しない。独立レビューによる3件を修正し、関連17件、端末判断と日々の言葉34件、変更したSwift 7ファイルの構文を確認。実機の試験とは区別する。
- [x] 保存拒否時の停止・別プロセスでの消去再試行、28暦日超過時の除去をSwiftで検証。先行する音声版と14日比較の変更を重ね、Swift 16ファイルと関連67件が合格。6言語の録音1,308件はGit上のファイル名と対応。配布用の実機確認は別に行う。
- [ ] 4d 配布担当と開示項目・版を照合し、先行版の本人消去・撤回・14日の比較を維持して配布する。端末で選択、初日の法話、翌日の法話、表示後の実践保存と訂正、週だけの解除、別人への切替を確認する。

### Task 5: 配備先で月の実費を照合する

- [x] [開発側](https://github.com/Daisuke134/anicca/pull/10496)と[配備先](https://github.com/Daisuke134/anicca-manager-product/pull/108)の実装を統合。配備元 `c4332c5a` は [Railway](https://railway.com/project/f9c524cb-ba4a-43bb-9639-ff736afd9ec1/service/038bc3d5-3566-4210-8230-9e208308aea3?id=b18e43ae-63de-4bd6-aad5-e50f9ca38c23&environmentId=039eb0fd-b017-458f-947d-f3f55a0b3c04) と GitHub の両方で成功。費用・人数・消去・欠測を仮の入力で検証。日英の[説明](https://github.com/Daisuke134/anicca-products/pull/1402)を公開。
- [ ] iOS配布、本人の同意と表示、実践、週次の利用月を順に確認する。週次の月額と選択元別の実践率は未測定。端末内の比較を自動回収せず、欠測をゼロとしない。
