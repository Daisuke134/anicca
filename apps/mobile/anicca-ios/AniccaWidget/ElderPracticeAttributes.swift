import ActivityKit
import Foundation

/// 歩く瞑想の、ロック画面とダイナミックアイランドの中身。アプリと AniccaWidget の両方に入る。
struct ElderPracticeAttributes: ActivityAttributes {
    struct ContentState: Codable, Hashable {
        var endsAt: Date
        /// 止まっている間だけ、残りの秒。
        var left: Int?
    }

    var title: String
    var line: String
}
