import Foundation

/// Local civil dates are append-only: neither a gap nor a timezone change rewrites history.
final class UsageDayStore {
    private static let storageKey = "anicca.progress.used-days.v1"
    private let defaults: UserDefaults
    private(set) var days: Set<String>

    init(defaults: UserDefaults = .standard) {
        self.defaults = defaults
        days = Set(defaults.stringArray(forKey: Self.storageKey) ?? [])
    }

    var totalDays: Int { days.count }
    var earnedMilestones: [Int] { [7, 30, 100].filter { totalDays >= $0 } }

    @discardableResult
    func record(_ date: Date = Date(), timeZone: TimeZone = .current) -> Bool {
        days.formUnion(defaults.stringArray(forKey: Self.storageKey) ?? [])
        guard days.insert(Self.dayKey(date, timeZone: timeZone)).inserted else { return false }
        defaults.set(days.sorted(), forKey: Self.storageKey)
        return true
    }

    static func dayKey(_ date: Date, timeZone: TimeZone = .current) -> String {
        var calendar = Calendar(identifier: .gregorian)
        calendar.timeZone = timeZone
        let parts = calendar.dateComponents([.year, .month, .day], from: date)
        return String(format: "%04d-%02d-%02d", parts.year!, parts.month!, parts.day!)
    }
}
