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

enum WidgetWords {
    private static func pick(_ words: [String: String]) -> String {
        let language = Locale.preferredLanguages.first ?? "en"
        return words.first { language.hasPrefix($0.key) }?.value ?? words["en"] ?? ""
    }
    static var aware: String { pick(["ko": "알아차림", "ja": "気づき", "en": "Noticed", "es": "Notado", "fr": "Remarqué", "de": "Bemerkt", "pt": "Notou"]) }
    static var deeds: String { pick(["ko": "선행", "ja": "善行", "en": "Good", "es": "Bien", "fr": "Bien", "de": "Gutes", "pt": "Bem"]) }
    static var days: String { pick(["ko": "수행한 날", "ja": "修行した日", "en": "Days practised", "es": "Días de práctica", "fr": "Jours de pratique", "de": "Übungstage", "pt": "Dias de prática"]) }
    static var row: String { pick(["ko": "일 연속", "ja": "日つづいた修行", "en": "days in a row", "es": "días seguidos", "fr": "jours de suite", "de": "Tage in Folge", "pt": "dias seguidos"]) }
    static func line(_ look: ElderLook) -> String {
        switch look {
        case .morning: return pick(["ko": "좋은 아침이구나. 오늘의 한 방울은 이제부터란다.", "ja": "おはよう。今日の一滴は、これから。", "en": "Good morning. Today’s drop is still to come.", "es": "Buenos días. La gota de hoy está por llegar.", "fr": "Bonjour. La goutte du jour est à venir.", "de": "Guten Morgen. Der Tropfen von heute kommt noch.", "pt": "Bom dia. A gota de hoje ainda vem."])
        case .day: return pick(["ko": "마음은 지금 어디에 있니?", "ja": "心は、いま、どこにいる？", "en": "Where is your mind now?", "es": "¿Dónde está tu mente ahora?", "fr": "Où est ton esprit, là ?", "de": "Wo ist dein Geist gerade?", "pt": "Onde está a sua mente agora?"])
        case .night: return pick(["ko": "자기 전에 숨 한 번.", "ja": "寝る前に、息をひとつ。", "en": "One breath before sleep.", "es": "Una respiración antes de dormir.", "fr": "Un souffle avant de dormir.", "de": "Ein Atemzug vor dem Schlaf.", "pt": "Uma respiração antes de dormir."])
        case .done: return pick(["ko": "오늘의 한 방울이 모였단다.", "ja": "今日の一滴、たまったよ。", "en": "Today’s drop is in.", "es": "La gota de hoy ya está.", "fr": "La goutte du jour est là.", "de": "Der Tropfen von heute ist da.", "pt": "A gota de hoje já está."])
        }
    }
    static var about: String { pick(["ko": "노스님의 얼굴과 이어 온 날", "ja": "長老の顔と、つづく日", "en": "The elder’s face and your days in a row", "es": "El rostro del anciano y tus días seguidos", "fr": "Le visage de l’ancien et tes jours de suite", "de": "Das Gesicht des Alten und deine Tage in Folge", "pt": "O rosto do ancião e os seus dias seguidos"]) }
}

// Widget extension has its own target; keep its palette aligned with AppTheme.
enum WidgetAppearance {
    static let accent = Color(red: 48 / 255, green: 92 / 255, blue: 69 / 255)
    /// カメラの横は黒地、ホーム画面は部屋の絵。濃い緑では見えないので、いつも白。
    static let water = AstryxTokens.color.onDark
    /// 部屋の絵の上に重ねる暗さ。
    static let dusk = Color(red: 15 / 255, green: 26 / 255, blue: 20 / 255).opacity(0.4)
    static let label = Color(red: 57 / 255, green: 54 / 255, blue: 52 / 255)
    static let background = Color(red: 241 / 255, green: 241 / 255, blue: 232 / 255)
}
