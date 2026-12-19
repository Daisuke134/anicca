import AppIntents
import SwiftUI
import WidgetKit

@available(iOS 18.0, *)
struct AniccaWidgetControl: ControlWidget {
    static let kind: String = "ai.anicca.app.ios.AniccaWidget.today"

    var body: some ControlWidgetConfiguration {
        StaticControlConfiguration(kind: Self.kind) {
            ControlWidgetButton(action: OpenTodayIntent()) {
                Label("今日の一言", systemImage: "sun.max.fill")
            }
        }
        .displayName("今日の一言")
        .description("今日の介入を1タップで開く")
    }
}

@available(iOS 18.0, *)
struct OpenTodayIntent: AppIntent {
    static var title: LocalizedStringResource = "今日の介入を開く"
    static var openAppWhenRun: Bool = true

    func perform() async throws -> some IntentResult {
        .result(opensIntent: OpenURLIntent(URL(string: "anicca://today")!))
    }
}
