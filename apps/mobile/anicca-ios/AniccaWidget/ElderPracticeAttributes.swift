import ActivityKit
import AppIntents
import Foundation

/// 歩く瞑想の、ロック画面とダイナミックアイランドの中身。アプリと AniccaWidget の両方に入る。
struct ElderPracticeAttributes: ActivityAttributes {
    struct ContentState: Codable, Hashable {
        var endsAt: Date
        /// 止まっている間だけ、残りの秒。「やめるまで」の時は、過ぎた秒。
        var left: Int?
        /// 「やめるまで」の時だけ、始まった時刻。
        var since: Date?
    }

    var title: String
    var line: String
    var stop: String?

    nonisolated static let stopAsked = Notification.Name("elder.walk.stop")
}

/// 黒い所の「おわる」。アプリの中で動き、歩く瞑想を終える。
@available(iOS 17.0, *)
struct ElderWalkStop: LiveActivityIntent {
    static var title: LocalizedStringResource { "End" }
    static var isDiscoverable: Bool { false }

    func perform() async throws -> some IntentResult {
        await MainActor.run { NotificationCenter.default.post(name: ElderPracticeAttributes.stopAsked, object: nil) }
        return .result()
    }
}

/// つづく日。今日の修行がまだの夕方にだけ出す。
struct ElderRowAttributes: ActivityAttributes {
    struct ContentState: Codable, Hashable {
        var days: Int
    }

    var title: String
    var line: String
}
