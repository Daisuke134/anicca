import Foundation
import SwiftUI

// MARK: - AppGroup (Widget copy — same logic as main app)

enum AppGroup {
    private static let candidateIdentifiers = [
        "group.ai.anicca.app.ios",
        "group.ai.anicca.app"
    ]

    private static let resolvedSuiteName: String = {
        for identifier in candidateIdentifiers {
            if FileManager.default.containerURL(forSecurityApplicationGroupIdentifier: identifier) != nil {
                return identifier
            }
        }
        return candidateIdentifiers[0]
    }()

    private static let cachedDefaults: UserDefaults = {
        guard let defaults = UserDefaults(suiteName: resolvedSuiteName) else {
            fatalError("Unable to create UserDefaults for app group \(resolvedSuiteName)")
        }
        return defaults
    }()

    static var suiteName: String { resolvedSuiteName }
    static var userDefaults: UserDefaults { cachedDefaults }
}

// MARK: - Today's counts (written by ElderWidgetStore in the app)

struct ElderCounts {
    var aware = 0, deeds = 0, days = 0

    /// 日付が変わったら、今日の数は0に戻る。修行した日の合計は残る。
    static func load(on date: Date, from store: UserDefaults = AppGroup.userDefaults) -> ElderCounts {
        guard let saved = store.dictionary(forKey: "elder.widget") else { return ElderCounts() }
        let day = DateFormatter()
        day.calendar = Calendar(identifier: .gregorian)
        day.locale = Locale(identifier: "en_US_POSIX")
        day.dateFormat = "yyyy-MM-dd"
        let today = saved["day"] as? String == day.string(from: date)
        return ElderCounts(aware: today ? saved["aware"] as? Int ?? 0 : 0,
                           deeds: today ? saved["deeds"] as? Int ?? 0 : 0,
                           days: saved["days"] as? Int ?? 0)
    }
}

enum WidgetWords {
    private static func pick(_ words: [String: String]) -> String {
        let language = Locale.preferredLanguages.first ?? "en"
        return words.first { language.hasPrefix($0.key) }?.value ?? words["en"] ?? ""
    }
    static var aware: String { pick(["ja": "気づき", "en": "Noticed", "es": "Notado", "fr": "Remarqué", "de": "Bemerkt", "pt": "Notou"]) }
    static var deeds: String { pick(["ja": "善行", "en": "Good", "es": "Bien", "fr": "Bien", "de": "Gutes", "pt": "Bem"]) }
    static var days: String { pick(["ja": "修行した日", "en": "Days practised", "es": "Días de práctica", "fr": "Jours de pratique", "de": "Übungstage", "pt": "Dias de prática"]) }
    static var about: String { pick(["ja": "今日の気づきと善行、修行した日", "en": "Today’s noticing and good deeds, and your days of practice", "es": "Lo notado y el bien de hoy, y tus días de práctica", "fr": "Ce que tu as remarqué, le bien du jour et tes jours de pratique", "de": "Bemerktes und Gutes von heute und deine Übungstage", "pt": "O que notou, o bem de hoje e os seus dias de prática"]) }
}

// Widget extension has its own target; keep its palette aligned with AppTheme.
enum WidgetAppearance {
    static let accent = Color(red: 48 / 255, green: 92 / 255, blue: 69 / 255)
    /// カメラの横は黒地。濃い緑では見えないので、水がめの水と同じ色。
    static let water = Color(red: 0.486, green: 0.769, blue: 0.863)
    static let label = Color(red: 57 / 255, green: 54 / 255, blue: 52 / 255)
    static let background = Color(red: 241 / 255, green: 241 / 255, blue: 232 / 255)
    static let gradient = LinearGradient(
        colors: [background, Color(red: 227 / 255, green: 233 / 255, blue: 218 / 255)],
        startPoint: .topTrailing, endPoint: .bottomLeading
    )
}
