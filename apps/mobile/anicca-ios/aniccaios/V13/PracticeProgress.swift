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
        /// Rest passes left. Only `practice` has them.
        var passes = 0
        /// Days off a pass covered just before today's practice, or up to today while today is still open.
        var rested = 0
        /// How many more days the row stands if nothing else is practised.
        var stands: Int { current == 0 ? 0 : passes + (doneToday ? 1 : 0) }
    }

    /// A walk starts with this many rest passes and never holds more. A missed day spends one by itself, and
    /// every seventh day in the row brings one back. Nothing is stored: the same days always give the same answer.
    static let passLimit = 2
    static let passEvery = 7

    /// A row that broke a few days ago, with too few passes to cover the gap. Three kinds of practice on one day join it again.
    struct Mend: Equatable {
        /// Days in the row before the gap.
        let days: Int
        /// Kinds practised today, out of `mendKinds`.
        let done: Int
    }
    static let mendKinds = 3
    static let mendGap = 3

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
    /// The civil day on which the row first became this long.
    let reachedOn: [Int: String]
    /// Days with any practice, whatever the kind. An honest "that was hard" counts too.
    let practice: Streak
    let mend: Mend?
    /// Today's three kinds of practice joined a row that the passes could not hold.
    let joined: Bool
    /// Today holds the very first practice. Resting afterwards does not make another day the first.
    var firstDropToday: Bool { practiceDays == 1 && practice.doneToday }

    enum Milestone: String {
        case firstDrop = "first_drop"
        case firstSeven = "first_seven"
    }

    func milestone(since before: PracticeProgress, onLatestDay: Bool) -> Milestone? {
        guard onLatestDay, practice.doneToday else { return nil }
        if before.practiceDays == 0 && practiceDays == 1 { return .firstDrop }
        if before.practice.longest < 7 && practice.current == 7 { return .firstSeven }
        return nil
    }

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
        var kinds: [Date: Int] = [:]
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
                kinds[date] = [Kind.aware, .deeds, .meditation].filter { done[$0]?.contains(date) == true }.count
                    + (reflections.contains(date) ? 1 : 0)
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

        func distance(_ from: Date, _ to: Date) -> Int { calendar.dateComponents([.day], from: from, to: to).day ?? .max }

        var reached: [Int: String] = [:]
        func streak(_ days: Set<Date>, mending: Bool = false, on day: Date? = nil) -> Streak {
            var best = 0
            var run = 0
            var passes = Self.passLimit
            var rested = 0
            var previous: Date?
            for date in days.sorted() {
                let gap = previous.map { distance($0, date) } ?? .max
                // Passes come first. Three kinds of practice join only what the passes cannot cover.
                let covered = mending && gap <= passes + 1
                let joined = mending && gap <= Self.mendGap + 1 && run > 1 && kinds[date, default: 0] >= Self.mendKinds
                rested = covered ? gap - 1 : 0
                if covered { passes -= rested } else if !joined { passes = Self.passLimit }
                run = gap == 1 || covered || joined ? run + 1 : 1
                if run % Self.passEvery == 0 { passes = min(Self.passLimit, passes + 1) }
                if mending, day == nil, run > best { reached[run] = formatter.string(from: date) }
                best = max(best, run)
                previous = date
            }
            guard let lastDay = day ?? lastDay else { return Streak(current: 0, longest: best, doneToday: false, week: []) }
            // Today remains open for practice; explicit zero is not a moral failure.
            let off = previous.map { max(0, distance($0, lastDay) - 1) } ?? .max
            let standing = off <= (mending ? passes : 0)
            let week = (-6...0).map { delta in
                calendar.date(byAdding: .day, value: delta, to: lastDay).map(days.contains) ?? false
            }
            let doneToday = days.contains(lastDay)
            return Streak(current: standing ? run : 0, longest: best, doneToday: doneToday, week: week,
                          passes: mending && standing ? passes - off : 0, rested: !mending || !standing ? 0 : doneToday ? rested : off)
        }
        practice = streak(practiced, mending: true)
        reachedOn = reached
        if let lastDay, let last = practiced.filter({ $0 < lastDay }).max() {
            let before = streak(practiced.filter { $0 <= last }, mending: true, on: last)
            let today = kinds[lastDay, default: 0]
            let off = distance(last, lastDay) - 1
            let open = off > before.passes && off <= Self.mendGap && before.current > 1
            mend = open && today < Self.mendKinds ? Mend(days: before.current, done: today) : nil
            joined = open && today >= Self.mendKinds
        } else {
            mend = nil
            joined = false
        }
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
