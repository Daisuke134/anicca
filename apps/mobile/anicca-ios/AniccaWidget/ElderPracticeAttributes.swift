import ActivityKit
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
}

/// つづく日。今日の修行がまだの夕方にだけ出す。
struct ElderRowAttributes: ActivityAttributes {
    struct ContentState: Codable, Hashable {
        var days: Int
    }

    var title: String
    var line: String
}
