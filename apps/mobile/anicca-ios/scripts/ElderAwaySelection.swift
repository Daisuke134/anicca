/// Offline only. No scheduler, persistence, account lookup or analytics transport.
struct ElderAwaySelection {
    /// Supply only for a current account with measurement consent.
    struct Scope: Equatable {
        let owner: String
        let revision: Int
    }

    struct Arm: Equatable {
        let minute: Int
        let text: String
    }

    enum Response {
        case defaultTap, button(ReminderPlanner.BellAction), noTap

        var returnsToApp: Bool {
            switch self {
            case .defaultTap, .button(.back): return true
            default: return false
            }
        }
    }

    /// One final observation per request ID. nil means the fact is unknown.
    struct Result {
        let scope: Scope
        let arm: Arm
        let displayed: Bool?
        let response: Response?
        let practised: Bool?  // Completed practice in the existing two-hour window.
    }

    let choice: Arm
    let posterior: BetaDistribution
    let displays: Int
    let taps: Int
    let clickRate: Double?

    /// Compare only the caller's eligible automatic bell times. Keep the day's script.
    static func compare(last: String?, today: String, minutes: [Int],
                        authorized: Bool, paused: Bool, manual: Bool,
                        scope: Scope?, history: [String: Result],
                        sample: (BetaDistribution) -> Double = { $0.sample() }) -> Self? {
        guard authorized, !paused, !manual, let scope, !scope.owner.isEmpty,
              history.values.allSatisfy({ $0.scope == scope }) else { return nil }
        let missed = ElderPath.missed(from: last, to: today)
        guard [3, 7, 14].contains(missed),
              let slot = ElderPath.away.first(where: { $0.day == missed + 1 }),
              let line = ElderScript.notice(slot.id) else { return nil }

        let observations = history.values.filter { $0.arm.text == line.id }
        let shown = observations.filter { $0.displayed == true }
        let taps = observations.filter { $0.response?.returnsToApp == true }.count
        let complete = !shown.isEmpty && observations.allSatisfy { $0.displayed != nil }
            && shown.allSatisfy { $0.response != nil }
            && observations.allSatisfy { $0.response?.returnsToApp != true || $0.displayed == true }
        let candidates = Set(minutes).sorted().filter { ElderPath.pickable($0) == $0 }
        return candidates.map { minute in
            let arm = Arm(minute: minute, text: line.id)
            let outcomes = shown.filter { $0.arm == arm }.compactMap { $0.practised }
            let wins = outcomes.filter { $0 }.count
            let beta = BetaDistribution(alpha: Double(1 + wins), beta: Double(1 + outcomes.count - wins))
            let report = Self(choice: arm, posterior: beta, displays: shown.count, taps: taps,
                              clickRate: complete ? Double(taps) / Double(shown.count) : nil)
            return (report, sample(beta))
        }.max { $0.1 < $1.1 }?.0
    }
}
