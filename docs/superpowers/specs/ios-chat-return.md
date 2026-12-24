# キーボード送信後の重複入力を防ぐ

Run 49340144834 の 16b-chat-reply と 17-chat-or-state では送信した「こんにちは」が自分の吹き出しと入力欄の両方に残った。返信は1件で、入力欄には改行と再送可能な矢印が残る。画面から2回目の送信が実際に起きたとは判断しない。

縦型の入力欄は送信コールバックと末尾改行の編集通知をどちらの順でも受け得る。どちらが先でも1発言・1課金カウントで終了し、送信済みテキストと末尾改行の遅延反映を戻さない。新規入力・同じ内容の書き直し・複数行貼り付け・利用上限・音声入力を保護する。応答完了時に下書きを消さない。

Swiftの入力処理を両順で再生し、同じチャットのMaestro収録では返信後に送信矢印が消え、音声入力ボタンが見えることも確認する。実機での日本語変換と音声通話は別検証。

## 12月15日　再撮影後の訂正

Run 49351207457 は1つの送信と返信を表示した後、入力欄の送信矢印が残って失敗。250ミリ秒以内の1回の書き戻しだけを除外する案を棄却する。通知の順番と時刻は画像からは特定できない。

送信を受け付けた時点でエディタの識別子を更新する。前のエディタから届く編集・再送信は回数や時刻にかかわらず無効。次の入力欄からの同文の貼り付けは即時でも許可する。上限到達時は識別子と下書きを維持。既存のMaestro試験の合格条件は変更しない。

## Chat header and settings, 2026-12-15

In simulator run 49378947542 (202612150457), Gate 05 dispatched one touch at
(36, 86) inside the reported menu button bounds [14,64]–[59,109]. After the
wait the hierarchy still showed chat, with no menu sheet or goal editor.
Gate 06 had no JUnit report because the preceding failure blocked submission.
Run 49358522938 opened settings after focusing the composer on an earlier build.
The trace does not prove a specific SwiftUI cause.

Make the entire 44 × 44 menu label interactive, including the gap between the
two decorative lines of the plain button. Keep the shape inside the label.
Respect the existing action and accessibility identifier. Keep the icon,
visual dimensions, translation, gate selector and timeout unchanged. One tap
from the unfocused home must open settings. Saving the goal and dismissing the
sheet must restore the chat input and first message before the fresh-reply test.
A source test verifies the hit region declaration only. The seven-flow run
on the changed binary and a signed phone check remain necessary.

## Chat history and motion

When the reader has scrolled away from the bottom, preserve their position as messages arrive. Honor Reduce Motion for scrolling and dismissal. Type-check the actual SwiftUI motion helper as well as the pure scroll policy. Build and unit jobs in run 49718375206 stopped at the animation call before exercising the app.

Keep the mascot and name in a fixed row above the scrolling history in both keyboard states. Leave 10 pt above the first bubble inside the history. Measure bubble exposure from the scroll viewport’s own top edge (y = 0) to its measured bottom. Keep the foreground checks and the existing threshold of 20 pt or the full bubble for shorter replies. Preserve the header controls, composer and scroll policy.
