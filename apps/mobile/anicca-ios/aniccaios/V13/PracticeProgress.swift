import Foundation

/// Derived local civil-date metrics. This type neither stores nor transmits anything.
struct PracticeProgress {
    struct Entry {
        let precepts: [Int: Bool]
        let deeds: Int?
        let minutes: Int?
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
        if let lastDay {
            for (key, entry) in entries {
                guard let date = civil(key), date <= lastDay else { continue }
                if let minutes = entry.minutes, (0...1440).contains(minutes) {
                    minutesByDate[date] = minutes
                    if minutes > 0 { practiced.insert(date) }
                }
                if let deeds = entry.deeds, deeds >= 0 {
                    deedValues.append(deeds)
                    if deeds > 0 { practiced.insert(date) }
                }
                // Both true and false count as reflecting; never measure adherence.
                if entry.precepts.keys.contains(where: { (0..<5).contains($0) }) {
                    reflections.insert(date)
                    practiced.insert(date)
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

        let meditated = Set(minutesByDate.compactMap { $0.value > 0 ? $0.key : nil })
        meditationDays = meditated.count
        var best = 0
        var run = 0
        var previous: Date?
        for date in meditated.sorted() {
            if let previous, calendar.date(byAdding: .day, value: 1, to: previous) == date {
                run += 1
            } else {
                run = 1
            }
            best = max(best, run)
            previous = date
        }
        longestStreak = best

        var consecutive = 0
        if let lastDay {
            // Today remains open for practice; explicit zero is not a moral failure.
            var cursor: Date? = meditated.contains(lastDay) ? lastDay : calendar.date(byAdding: .day, value: -1, to: lastDay)
            while let date = cursor, meditated.contains(date) {
                consecutive += 1
                cursor = calendar.date(byAdding: .day, value: -1, to: date)
            }
        }
        currentStreak = consecutive

        recentDays = lastDay.map { today in
            (-6...0).compactMap { delta in
                guard let date = calendar.date(byAdding: .day, value: delta, to: today) else { return nil }
                return RecentDay(key: formatter.string(from: date), minutes: minutesByDate[date])
            }
        } ?? []
    }
}
