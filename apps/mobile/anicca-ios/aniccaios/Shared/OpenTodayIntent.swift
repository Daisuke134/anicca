import AppIntents
import Foundation

@available(iOS 16.4, *)
struct OpenTodayIntent: OpenIntent {
    static var title: LocalizedStringResource = "今日の介入を開く"
    static var openAppWhenRun: Bool = true

    @Parameter(title: "URL")
    var target: URL

    init() {
        self.target = URL(string: "anicca://today")!
    }

    init(target: URL) {
        self.target = target
    }
}

@available(iOS 16.4, *)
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
