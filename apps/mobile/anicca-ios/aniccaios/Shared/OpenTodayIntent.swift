import AppIntents
import Foundation

@available(iOS 18.0, *)
struct OpenTodayIntent: AppIntent {
    static var title: LocalizedStringResource = "今日の介入を開く"
    static var openAppWhenRun: Bool = true

    func perform() async throws -> some IntentResult {
        .result(opensIntent: OpenURLIntent(URL(string: "anicca://today")!))
    }
}

@available(iOS 18.0, *)
struct AniccaAppShortcuts: AppShortcutsProvider {
    static var appShortcuts: [AppShortcut] {
        AppShortcut(
            intent: OpenTodayIntent(),
            phrases: [
                "今日の一言を開く in \(.applicationName)",
                "Open today's intervention in \(.applicationName)"
            ],
            shortTitle: "今日の一言",
            systemImageName: "sun.max.fill"
        )
    }
}
