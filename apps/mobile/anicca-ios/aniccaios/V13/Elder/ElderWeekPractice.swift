import Foundation

/// One owner's local record. The caller supplies verified foreground views and saved practice.
struct ElderWeekPractice: Codable, Equatable {
    enum Source: String, Codable {
        case device, weekly, daily, manual, fallback, ineligible, mixed
    }

    struct Counts {
        var shown = 0, observing = 0, confirmed = 0, unknown = 0
        var sit = 0, walk = 0, session = 0, deed = 0, precepts = 0
    }

    private struct Day: Codable, Equatable {
        let shown: Date
        var source: Source
        let initialDeeds: Int?
        let initiallyComplete: Bool?
        var sit = false, walk = false, deed = false, precepts = false
    }

    private var days: [String: Day] = [:]

    private static func key(_ date: Date) -> String {
        let parts = Calendar(identifier: .gregorian).dateComponents([.year, .month, .day], from: date)
        return String(format: "%04d-%02d-%02d", parts.year!, parts.month!, parts.day!)
    }

    mutating func show(day: String, at: Date, source: Source, deeds: Int?, complete: Bool?) {
        guard Self.key(at) == day else { return }
        trim(at: at)
        if let prior = days[day] {
            if prior.source != source { days[day]?.source = .mixed }
            return
        }
        days[day] = Day(shown: at, source: source, initialDeeds: deeds, initiallyComplete: complete)
    }

    /// Use the current saved totals, so correcting an entry also corrects the outcome.
    mutating func update(day: String, at: Date, deeds: Int?, complete: Bool?) {
        guard var record = days[day], at > record.shown, Self.key(at) == day else { return }
        if let baseline = record.initialDeeds, baseline >= 0, let deeds {
            record.deed = deeds > baseline
        }
        if let complete { record.precepts = record.initiallyComplete == false && complete }
        days[day] = record
    }

    mutating func session(start: Date, end: Date, seconds: Int, walking: Bool) {
        let day = Self.key(start)
        guard seconds >= 30, end.timeIntervalSince(start) >= 30, Self.key(end) == day,
              let record = days[day], start > record.shown else { return }
        if walking { days[day]?.walk = true } else { days[day]?.sit = true }
    }

    mutating func trim(at: Date) {
        let calendar = Calendar(identifier: .gregorian)
        guard let first = calendar.date(byAdding: .day, value: -27, to: at) else { return }
        let lower = calendar.component(.era, from: first) == 1 ? Self.key(first) : "0001-01-01"
        let today = Self.key(at)
        days = days.filter { lower <= $0.key && $0.key <= today }
    }

    func summary(at: Date) -> [Source: Counts] {
        var recent = self
        recent.trim(at: at)
        let today = Self.key(at)
        var result: [Source: Counts] = [:]
        for (day, record) in recent.days {
            var count = result[record.source, default: Counts()]
            count.shown += 1
            // Today's observations can still change through corrections or another source.
            if day == today {
                count.observing += 1
            } else {
                if record.sit { count.sit += 1 }
                if record.walk { count.walk += 1 }
                if record.sit || record.walk { count.session += 1 }
                if record.deed { count.deed += 1 }
                if record.precepts { count.precepts += 1 }
                if record.sit || record.walk || record.deed || record.precepts {
                    count.confirmed += 1
                } else {
                    count.unknown += 1
                }
            }
            result[record.source] = count
        }
        return result
    }
}
