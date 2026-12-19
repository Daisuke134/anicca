import Foundation
import WidgetKit

struct TodayIntervention: Equatable {
    let line: String
    let emoji: String
    let nextStagedAt: Date?
    let doneAt: Date?

    var done: Bool { doneAt != nil }
}

enum TodayInterventionSelector {
    static func pick(
        struggles: [String],
        texts: [String: [String]],
        date: Date,
        calendar: Calendar = .current,
        fallback: String
    ) -> (line: String, emoji: String) {
        let dayOfYear = calendar.ordinality(of: .day, in: .year, for: date) ?? 1
        guard !struggles.isEmpty else { return (fallback, "🪷") }
        let problemKey = struggles[dayOfYear % struggles.count]
        let pool = texts[problemKey] ?? []
        let emoji = ProblemType(rawValue: problemKey)?.icon ?? "🪷"
        guard !pool.isEmpty else { return (fallback, emoji) }
        return (pool[dayOfYear % pool.count], emoji)
    }

    static func fallbackLine(locale: Locale = .current) -> String {
        let preferred = locale.identifier
        if preferred.hasPrefix("ja") { return "自分に優しくしよう。" }
        if preferred.hasPrefix("es") { return "Sé amable contigo mismo." }
        return "Be kind to yourself."
    }
}

@MainActor
final class TodayInterventionStore {
    static let shared = TodayInterventionStore()
    static let doneAtKey = "today-intervention.doneAt"

    private init() {}

    func snapshot(now: Date = Date(), nextStagedAt: Date? = nil) -> TodayIntervention {
        let picked = TodayInterventionSelector.pick(
            struggles: NudgeWidgetDataStore.loadStruggles(),
            texts: NudgeWidgetDataStore.loadTexts(),
            date: now,
            fallback: TodayInterventionSelector.fallbackLine()
        )
        let doneAt = UserDefaults.standard.object(forKey: Self.doneAtKey) as? Date
        let doneToday = doneAt.map { Calendar.current.isDate($0, inSameDayAs: now) } ?? false
        return TodayIntervention(
            line: picked.line,
            emoji: picked.emoji,
            nextStagedAt: nextStagedAt,
            doneAt: doneToday ? doneAt : nil
        )
    }

    func markDone(now: Date = Date()) {
        UserDefaults.standard.set(now, forKey: Self.doneAtKey)
        WidgetCenter.shared.reloadAllTimelines()
    }
}
