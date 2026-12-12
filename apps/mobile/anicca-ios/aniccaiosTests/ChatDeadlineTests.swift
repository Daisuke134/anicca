import Testing
import Foundation
@testable import aniccaios

/// 「Anicca is thinking ...」が出たまま返答が来ない不具合の再発防止:
/// 返答待ちには必ず総時間の上限があり、超えたら nil (= 画面は再試行ボタンを出す) になること。
struct ChatDeadlineTests {
    @Test func returnsResultWhenOperationFinishesBeforeDeadline() async {
        let r = await ChatDeadline.run(seconds: 5) { "reply" }
        #expect(r == "reply")
    }

    @Test func returnsNilWhenOperationNeverFinishes() async {
        let start = Date()
        let r: String? = await ChatDeadline.run(seconds: 0.3) {
            // 期限でキャンセルされると sleep が throw して抜ける (本物の URLSession も同様)
            try? await Task.sleep(nanoseconds: 60_000_000_000)
            return Task.isCancelled ? nil : "late"
        }
        #expect(r == nil)
        #expect(Date().timeIntervalSince(start) < 5)
    }

    @Test func replyDeadlineIsShorterThanOldWorstCase() {
        // 旧: 3回 x (20秒 + 起こし60秒) まで待った。新: 45秒で打ち切る。
        #expect(ChatClient.replyDeadlineSeconds <= 60)
        #expect(ChatClient.replyDeadlineSeconds > 20)
    }
}
