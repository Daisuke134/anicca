import Foundation

/// Derived local civil-date metrics. This type neither stores nor transmits anything.
struct PracticeProgress {
    struct Entry {
        let precepts: [Int: Bool]
        let deeds: Int?
        let minutes: Int?
        /// Times the person tapped "I'm aware now" during the day.
        var aware: Int? = nil
    }

    /// Four things a day can hold. Precepts count only when all five were answered as kept.
    enum Kind: String, CaseIterable { case aware, precepts, deeds, meditation }

    struct Streak: Equatable {
        let current: Int
        let longest: Int
        let doneToday: Bool
        /// Oldest first, today last.
        let week: [Bool]
    }

    struct RecentDay: Equatable {
        let key: String
        /// nil means no meditation record; 0 means explicitly recorded zero.
        let minutes: Int?
    }

    let totalMinutes: Int?
    let totalKindActs: Int?
    let reflectionDays: Int
    let meditationDays: Int
    let practiceDays: Int
    let currentStreak: Int
    let longestStreak: Int
    let recentDays: [RecentDay]
    let streaks: [Kind: Streak]
    /// Days with any practice, whatever the kind. An honest "that was hard" counts too.
    let practice: Streak

    init(entries: [String: Entry], today: String) {
        // Stored keys are civil Gregorian days, not UTC event timestamps.
        // Use UTC only as a stable arithmetic coordinate system for those civil labels.
        var calendar = Calendar(identifier: .gregorian)
        calendar.timeZone = TimeZone(secondsFromGMT: 0)!
        let formatter = DateFormatter()
        formatter.calendar = calendar
        formatter.timeZone = calendar.timeZone
        formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.dateFormat = "yyyy-MM-dd"
        formatter.isLenient = false
        func civil(_ key: String) -> Date? {
            guard key.utf8.count == 10, let day = formatter.date(from: key),
                  formatter.string(from: day) == key else { return nil }
            return day
        }

        let lastDay = civil(today)
        var minutesByDate: [Date: Int] = [:]
        var deedValues: [Int] = []
        var reflections: Set<Date> = []
        var practiced: Set<Date> = []
        var done: [Kind: Set<Date>] = [:]
        if let lastDay {
            for (key, entry) in entries {
                guard let date = civil(key), date <= lastDay else { continue }
                if let minutes = entry.minutes, (0...1440).contains(minutes) {
                    minutesByDate[date] = minutes
                    if minutes > 0 { practiced.insert(date); done[.meditation, default: []].insert(date) }
                }
                if let deeds = entry.deeds, deeds >= 0 {
                    deedValues.append(deeds)
                    if deeds > 0 { practiced.insert(date); done[.deeds, default: []].insert(date) }
                }
                // Both true and false count as reflecting; never measure adherence.
                if entry.precepts.keys.contains(where: { (0..<5).contains($0) }) {
                    reflections.insert(date)
                    practiced.insert(date)
                }
                if (0..<5).allSatisfy({ entry.precepts[$0] == true }) { done[.precepts, default: []].insert(date) }
                if let aware = entry.aware, aware > 0 {
                    practiced.insert(date)
                    done[.aware, default: []].insert(date)
                }
            }
        }

        func sum(_ values: [Int]) -> Int? {
            guard !values.isEmpty else { return nil }
            var total = 0
            for value in values {
                let (next, overflow) = total.addingReportingOverflow(value)
                guard !overflow else { return nil }
                total = next
            }
            return total
        }
        totalMinutes = sum(Array(minutesByDate.values))
        totalKindActs = sum(deedValues)
        reflectionDays = reflections.count
        practiceDays = practiced.count

        func streak(_ days: Set<Date>) -> Streak {
            var best = 0
            var run = 0
            var previous: Date?
            for date in days.sorted() {
                if let previous, calendar.date(byAdding: .day, value: 1, to: previous) == date {
                    run += 1
                } else {
                    run = 1
                }
                best = max(best, run)
                previous = date
            }
            guard let lastDay else { return Streak(current: 0, longest: best, doneToday: false, week: []) }
            var consecutive = 0
            // Today remains open for practice; explicit zero is not a moral failure.
            var cursor: Date? = days.contains(lastDay) ? lastDay : calendar.date(byAdding: .day, value: -1, to: lastDay)
            while let date = cursor, days.contains(date) {
                consecutive += 1
                cursor = calendar.date(byAdding: .day, value: -1, to: date)
            }
            let week = (-6...0).map { delta in
                calendar.date(byAdding: .day, value: delta, to: lastDay).map(days.contains) ?? false
            }
            return Streak(current: consecutive, longest: best, doneToday: days.contains(lastDay), week: week)
        }
        practice = streak(practiced)
        streaks = Dictionary(uniqueKeysWithValues: Kind.allCases.map { ($0, streak(done[$0] ?? [])) })
        let meditation = streak(done[.meditation] ?? [])
        meditationDays = done[.meditation]?.count ?? 0
        longestStreak = meditation.longest
        currentStreak = meditation.current

        recentDays = lastDay.map { today in
            (-6...0).compactMap { delta in
                guard let date = calendar.date(byAdding: .day, value: delta, to: today) else { return nil }
                return RecentDay(key: formatter.string(from: date), minutes: minutesByDate[date])
            }
        } ?? []
    }
}
