import Foundation

@main
struct AnnualChoiceTests {
    static func main() {
        var calendar = Calendar(identifier: .gregorian)
        calendar.timeZone = TimeZone(identifier: "America/Los_Angeles")!
        let today = calendar.date(from: DateComponents(year: 2026, month: 2, day: 7, hour: 10))!
        func day(_ n: Int) -> Date { calendar.date(byAdding: .day, value: n, to: today)! }
        let suite = UUID().uuidString
        defer { UserDefaults(suiteName: suite)!.removePersistentDomain(forName: suite) }
        var plan = SubscriptionInfo.free
        plan.plan = .pro
        plan.status = "canceled"
        plan.productIdentifier = "ai.anicca.app.ios.yearly.b"
        plan.willRenew = false
        plan.currentPeriodEnd = day(40)
        let current = plan
        func due(_ offset: Int = 0, days: Int = 7, practiced: Bool = true, paid: Bool = true) -> AnnualChoice? {
            let entries = Dictionary(uniqueKeysWithValues: (1...days).map {
                (String(format: "2026-02-%02d", $0), PracticeProgress.Entry(precepts: [:], deeds: 1, minutes: nil))
            })
            let progress = PracticeProgress(entries: entries, today: practiced ? "2026-02-07" : "2026-02-09")
            return AnnualChoice.due(plan, verifiedPaidPeriod: paid, progress: progress,
                                    now: day(offset), calendar: calendar, store: UserDefaults(suiteName: suite)!)
        }
        precondition(due(days: 6) == nil && due(practiced: false) == nil && due(paid: false) == nil)
        for status in ["trialing", "billing_issue", "expired", "unknown"] {
            plan.status = status
            precondition(due() == nil)
        }
        plan = current
        for renewal in [true, nil] {
            plan.willRenew = renewal
            precondition(due() == nil)
        }
        plan = current
        for product in ["monthly.b", "lifetime", "annual", "unknown"] {
            plan.productIdentifier = "ai.anicca.app.ios." + product
            precondition(due() == nil)
        }
        plan = current
        precondition(due(40) == nil && due()?.stage == .seventh)
        let first = due()!
        precondition(first.answer(.stop) == nil)
        precondition(first.shown()?.name == "renewal_shown")
        precondition(first.shown() == nil && due() == nil)
        precondition(first.answer(.stop)?.properties == ["flow":"v13", "stage":"seventh", "answer":"stop"])
        precondition(first.answer(.on) == nil && due(9) == nil)
        let last = due(10, practiced: false)!
        precondition(last.stage == .last && last.shown()?.properties == ["flow":"v13", "stage":"last"])
        precondition(last.answer(.stop)?.name == "renewal_answered" && due(11) == nil)
        plan.currentPeriodEnd = day(20)
        let next = due()!
        precondition(next.shown() != nil && next.answer(.on)?.properties["answer"] == "on")
        precondition(due(1) == nil)
        plan.currentPeriodEnd = day(21)
        let late = due()!
        precondition(late.shown() != nil && late.answer(.stop) != nil && due() == nil)
        precondition(due(1)?.stage == .last)
        plan.productIdentifier = "ai.anicca.app.ios.annual"
        plan.plan = .free
        plan.status = "expired"
        precondition(due(20) == nil && due(21, paid: false) == nil)
        let old = due(21)!
        precondition(old.stage == .expired && old.offerProductID == "ai.anicca.app.ios.yearly.b")
        precondition(first.offerProductID == nil && last.offerProductID == nil)
        precondition(old.shown() != nil && old.answer(.on) == nil && due(22) == nil)
        print("AnnualChoiceTests: PASS")
    }
}
