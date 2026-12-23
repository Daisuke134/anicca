import Combine
import Foundation

/// Full BCP-47 locale passed to the Manager model (any language, no fixed list).
/// `ANICCA_LANG` is the existing test override; otherwise device preferred language.
enum UICopyLocale {
    static var current: String {
        if let forced = UserDefaults.standard.string(forKey: "ANICCA_LANG"), !forced.isEmpty { return forced }
        return Locale.preferredLanguages.first ?? Locale.current.identifier
    }
}

/// Stable copy intents for the GB-309 screens. The intent key is not copy; the text
/// is generated at runtime by the Manager model for the device locale.
enum UICopyIntent {
    static let tabHome = "tab.home"
    static let tabInterview = "tab.interview"
    static let tabFuture = "tab.future"
    static let tabShare = "tab.share"
    static let interviewTitle = "interview.title"
    static let interviewSubtitle = "interview.subtitle"
    static let interviewStart = "interview.start"
    static let growthTitle = "growth.title"
    static let growthSubtitle = "growth.subtitle"
    static let growthShare = "growth.share"
    static let menuVoice = "menu.voice"
    static let menuHabitsEmpty = "menu.habits.empty"
    static let menuHabitsHeader = "menu.habits.header"
    static let menuReminders = "menu.reminders"
    static let menuPro = "menu.pro"
    static let menuProPrice = "menu.pro.price"
    static let menuFeedback = "menu.feedback"
    static let menuData = "menu.data"
    static let menuAbout = "menu.about"
    static let menuSources = "menu.sources"
    static let menuPrivacy = "menu.privacy"
    static let menuTerms = "menu.terms"
    static let menuVersion = "menu.version"
    static let menuTitle = "menu.title"
    static let menuClose = "menu.close"
    static let all: [String] = [
        tabHome, tabInterview, tabFuture, tabShare,
        interviewTitle, interviewSubtitle, interviewStart,
        growthTitle, growthSubtitle, growthShare,
        menuVoice, menuHabitsEmpty, menuHabitsHeader, menuReminders, menuPro, menuProPrice,
        menuFeedback, menuData, menuAbout, menuSources, menuPrivacy, menuTerms, menuVersion,
        menuTitle, menuClose,
    ]
}

/// Stores model-generated UI copy cached by (locale, intent). Entries exist only
/// after the Manager model returns them; there is no pre-written translation here.
@MainActor
final class UICopyStore: ObservableObject {
    static let shared = UICopyStore()
    private static let key = "anicca.uicopy.v1"
    private static let ttl: TimeInterval = 6 * 60 * 60

    private struct Entry: Codable {
        var strings: [String: String]
        var fetchedAt: TimeInterval
    }

    @Published private(set) var strings: [String: String] = [:]
    private var cache: [String: Entry]
    private var loading = false

    init() {
        if let data = UserDefaults.standard.data(forKey: Self.key),
           let saved = try? JSONDecoder().decode([String: Entry].self, from: data) {
            cache = saved
        } else {
            cache = [:]
        }
        strings = cache[UICopyLocale.current]?.strings ?? [:]
    }

    /// Layout and accessibility labels must still work on first launch or without a network.
    /// Keep the same model-generated copy whenever a usable value has arrived.
    func text(_ intent: String, fallback: @autoclosure () -> String = "") -> String {
        guard let generated = strings[intent],
              !generated.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
        else { return fallback() }
        return generated
    }

    func refresh() async {
        let locale = UICopyLocale.current
        if let entry = cache[locale],
           Date().timeIntervalSince1970 - entry.fetchedAt < Self.ttl,
           UICopyIntent.all.allSatisfy({ entry.strings[$0]?.isEmpty == false }) {
            strings = entry.strings
            return
        }
        guard !loading else { return }
        loading = true
        defer { loading = false }
        guard let base = ManagerConfig.baseURL,
              let fetched = await ChatClient(baseURL: base).fetchUICopy(locale: locale, intents: UICopyIntent.all),
              !fetched.isEmpty else { return }
        var merged = cache[locale]?.strings ?? [:]
        merged.merge(fetched) { _, new in new }
        cache[locale] = Entry(strings: merged, fetchedAt: Date().timeIntervalSince1970)
        strings = merged
        if let data = try? JSONEncoder().encode(cache) {
            UserDefaults.standard.set(data, forKey: Self.key)
        }
    }
}
