import ActivityKit
import Foundation

struct AniccaWidgetAttributes: ActivityAttributes {
    public struct ContentState: Codable, Hashable {
        var line: String
        var emoji: String
        var nextStagedAt: Date?
        var done: Bool
    }
    var startedAt: Date
}
