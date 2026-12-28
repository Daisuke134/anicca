import Foundation

/// 本人が始めた時だけ作る。日番号は開始時を0とし、暦やタイムゾーンに依存しない。
struct OnePractice: Codable, Equatable {
    enum Goal: String, Codable, CaseIterable { case alcohol, tobacco, aware }
    enum Answer: String, Codable { case yes, no, skip }

    private struct Reply: Codable, Equatable {
        let answer: Answer
        let at: Date
    }

    private struct Day: Codable, Equatable {
        let cue: Bool
        let probability: Double
        var endedWhilePaused = false
        var shownAt: Date?
        var reply: Reply?
    }

    struct Summary: Equatable {
        var ended = 0, shown = 0, answered = 0, achieved = 0, missing = 0, skipped = 0
        var pending = 0, pausedDays = 0
    }

    let protocolVersion: String
    let id: UUID
    let goal: Goal
    let startedAt: Date
    private(set) var paused = false
    private var days: [Day]
    private(set) var updatedAt: Date
    private static let duration: TimeInterval = 86_400

    init(goal: Goal, now: Date, draw: () -> Bool = { Bool.random() }) {
        protocolVersion = "local-one-practice-v1"
        id = UUID()
        self.goal = goal
        startedAt = now
        updatedAt = now
        days = (0..<14).map { _ in Day(cue: draw(), probability: 0.5) }
    }

    func interval(for day: Int) -> DateInterval {
        DateInterval(start: startedAt.addingTimeInterval(Double(day) * Self.duration), duration: Self.duration)
    }

    private func window(at now: Date) -> Int? {
        let elapsed = now.timeIntervalSince(startedAt)
        guard elapsed >= 0, elapsed < 15 * Self.duration else { return nil }
        return Int(elapsed / Self.duration)
    }

    var isValid: Bool {
        guard protocolVersion == "local-one-practice-v1", days.count == 14,
              updatedAt >= startedAt, startedAt >= .distantPast, updatedAt <= .distantFuture else { return false }
        for (day, row) in days.enumerated() {
            guard row.probability == 0.5 else { return false }
            if row.endedWhilePaused {
                guard interval(for: day).end <= updatedAt, row.reply == nil else { return false }
            }
            if let shown = row.shownAt {
                guard row.cue, window(at: shown) == day, shown <= updatedAt else { return false }
                if day > 0 && !days[day - 1].endedWhilePaused {
                    guard let prior = days[day - 1].reply, prior.at <= shown else { return false }
                }
            }
            if let reply = row.reply {
                guard window(at: reply.at) == day + 1, reply.at <= updatedAt else { return false }
            }
        }
        return true
    }

    func currentDay(at now: Date) -> Int? {
        guard let day = window(at: now), days.indices.contains(day) else { return nil }
        return day
    }

    /// 最終日の回答だけは、14日間が終わった後にも丸一日受け付ける。
    func questionDay(at now: Date) -> Int? {
        guard !paused, now >= updatedAt, let today = window(at: now), today > 0,
              days.indices.contains(today - 1), !days[today - 1].endedWhilePaused,
              days[today - 1].reply == nil else { return nil }
        return today - 1
    }

    func cueDay(at now: Date) -> Int? {
        guard !paused, now >= updatedAt, let day = currentDay(at: now), days[day].cue,
              questionDay(at: now) == nil else { return nil }
        return day
    }

    @discardableResult
    mutating func markShown(id: UUID, day: Int, now: Date) -> Bool {
        guard id == self.id, cueDay(at: now) == day, days[day].shownAt == nil else { return false }
        days[day].shownAt = now
        updatedAt = now
        return true
    }

    @discardableResult
    mutating func answer(_ answer: Answer, id: UUID, day: Int, now: Date) -> Bool {
        guard id == self.id, questionDay(at: now) == day else { return false }
        days[day].reply = Reply(answer: answer, at: now)
        updatedAt = now
        return true
    }

    @discardableResult
    mutating func setPaused(_ paused: Bool, id: UUID, now: Date) -> Bool {
        guard id == self.id, self.paused != paused, paused || now >= updatedAt else { return false }
        if !paused {
            // 時計を戻して休止したときも、最後に確定した記録より前へ戻らない。
            for day in days.indices {
                let end = interval(for: day).end
                if updatedAt < end && end <= now { days[day].endedWhilePaused = true }
            }
        }
        self.paused = paused
        updatedAt = max(now, updatedAt)
        return true
    }

    func summary(cue: Bool, at now: Date) -> Summary {
        let asOf = max(now, updatedAt)
        var result = Summary()
        for (day, row) in days.enumerated() where row.cue == cue && interval(for: day).end <= asOf {
            result.ended += 1
            if row.shownAt != nil { result.shown += 1 }
            guard let reply = row.reply else {
                let end = interval(for: day).end
                // 休止中の日は再開するまで endedWhilePaused がまだ保存されていない。
                if row.endedWhilePaused || (paused && updatedAt < end) {
                    result.pausedDays += 1
                } else if asOf < end.addingTimeInterval(Self.duration) {
                    result.pending += 1
                } else {
                    result.missing += 1
                }
                continue
            }
            if reply.answer == .skip {
                result.skipped += 1
            } else {
                result.answered += 1
                if reply.answer == (goal == .aware ? .yes : .no) { result.achieved += 1 }
            }
        }
        return result
    }
}
