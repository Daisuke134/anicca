import Foundation

@main
struct UsageDayStoreTests {
    static func main() {
        let suite = "UsageDayStoreTests.\(UUID().uuidString)"
        let defaults = UserDefaults(suiteName: suite)!
        defer { defaults.removePersistentDomain(forName: suite) }
        let utc = TimeZone(secondsFromGMT: 0)!
        func date(_ value: String) -> Date { ISO8601DateFormatter().date(from: value)! }
        let store = UsageDayStore(defaults: defaults)
        precondition(store.totalDays == 0)
        precondition(store.record(date("2025-12-31T01:00:00Z"), timeZone: utc))
        precondition(!store.record(date("2025-12-31T23:59:00Z"), timeZone: utc))
        precondition(store.totalDays == 1, "Repeated opens count once")
        store.record(date("2026-01-01T00:00:00Z"), timeZone: utc)
        store.record(date("2026-06-15T12:00:00Z"), timeZone: utc)
        precondition(store.totalDays == 3, "Month-long gaps and year changes never reset days")
        let restored = UsageDayStore(defaults: defaults)
        precondition(restored.days == ["2025-12-31", "2026-01-01", "2026-06-15"])
        precondition(restored.earnedMilestones.isEmpty, "Ordinary days are not milestones")
        // A new local day at the same UTC date counts; old civil dates remain fixed.
        restored.record(date("2026-06-15T23:30:00Z"), timeZone: TimeZone(secondsFromGMT: 9 * 3600)!)
        precondition(restored.days.contains("2026-06-16"))
        restored.record(date("2026-06-15T23:30:00Z"), timeZone: utc)
        precondition(restored.totalDays == 4, "Travel back to an already recorded day is idempotent")
        restored.record(date("2025-12-30T12:00:00Z"), timeZone: utc)
        precondition(restored.totalDays == 5, "Clock rollback must not remove history")
        // Two store instances must merge persisted days rather than overwrite history.
        store.record(date("2026-07-01T12:00:00Z"), timeZone: utc)
        precondition(store.totalDays == 6)
        precondition(store.earnedMilestones.isEmpty)
        store.record(date("2026-07-02T12:00:00Z"), timeZone: utc)
        precondition(store.earnedMilestones == [7])
        let start = date("2027-01-01T12:00:00Z")
        for index in 0..<93 {
            store.record(start.addingTimeInterval(Double(index) * 86400), timeZone: utc)
            if index == 22 { precondition(store.earnedMilestones == [7, 30]) }
        }
        precondition(store.totalDays == 100)
        precondition(store.earnedMilestones == [7, 30, 100])
        store.record(date("2030-01-01T12:00:00Z"), timeZone: utc)
        let final = UsageDayStore(defaults: defaults)
        precondition(final.totalDays == 101)
        precondition(final.earnedMilestones == [7, 30, 100], "Earned celebrations survive gaps and relaunch")
        print("UsageDayStoreTests: PASS")
    }
}
