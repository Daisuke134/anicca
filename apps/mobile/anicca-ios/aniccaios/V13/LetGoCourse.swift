import Foundation

/// "14 days of letting go": the content and the rules, without any screen or purchase.
/// Answers stay on this device. A missed day changes nothing; the next day simply waits.
struct LetGoCourse {
    struct Copy: Decodable, Equatable {
        let title: String
        let meaning: String
        let practice: String
        let question: String
    }

    struct Day: Decodable, Equatable {
        let day: Int
        let phase: String
        /// Where the teaching comes from. The words are our own summary, never a quotation.
        let ref: String
        let minutes: Int
        let text: [String: Copy]

        func copy(_ language: String) -> Copy? { text[language] ?? text["en"] }
    }

    enum Feeling: String, Codable {
        case lighter, same, heavier

        /// The same scale as "how did you feel after this reply" (`ReplyBenefit.Rating`), so both can be read together.
        var benefitScore: Double {
            switch self {
            case .lighter: return ReplyBenefit.Rating.lighter.rawValue
            case .same: return ReplyBenefit.Rating.same.rawValue
            case .heavier: return ReplyBenefit.Rating.worse.rawValue
            }
        }
    }

    struct Progress: Codable, Equatable {
        /// Course day to the local civil date it was finished on ("2027-01-10").
        var finished: [Int: String] = [:]
        /// How much repeating thoughts troubled the person over the last 24 hours, 0...10.
        var trouble: [Int: Int] = [:]
        var feelings: [Int: Feeling] = [:]
        /// What the person wrote for each day. Never sent anywhere.
        var notes: [Int: String] = [:]
    }

    static let freeDays = 3
    static let length = 14
    /// Day 0 is before starting. Day 28 is two weeks after the last practice.
    static let checkpoints = [0, 7, 14, 28]

    static func load(from bundle: Bundle = .main) throws -> [Day] {
        guard let url = bundle.url(forResource: "let-go-course", withExtension: "json") else {
            throw CocoaError(.fileNoSuchFile)
        }
        return try JSONDecoder().decode([Day].self, from: Data(contentsOf: url))
    }

    /// The day to practise today, or nil when today's is done or the course is over.
    static func current(_ progress: Progress, today: String) -> Int? {
        guard !progress.finished.values.contains(today) else { return nil }
        return (1...length).first { progress.finished[$0] == nil }
    }

    static func isOpen(_ day: Int, unlocked: Bool) -> Bool {
        (1...length).contains(day) && (unlocked || day <= freeDays)
    }

    static func finish(_ day: Int, feeling: Feeling?, today: String, in progress: inout Progress) {
        guard current(progress, today: today) == day else { return }
        progress.finished[day] = today
        progress.feelings[day] = feeling
    }

    static func record(trouble: Int, at checkpoint: Int, in progress: inout Progress) {
        guard checkpoints.contains(checkpoint), (0...10).contains(trouble),
              progress.trouble[checkpoint] == nil else { return }
        progress.trouble[checkpoint] = trouble
    }

    /// The question to ask now, or nil. Asked before day 1, after days 7 and 14, and two weeks after the last day.
    static func dueCheckpoint(_ progress: Progress, today: String) -> Int? {
        if progress.trouble[0] == nil, progress.finished.isEmpty { return 0 }
        if let last = progress.finished[14] {
            if let end = date(last), let now = date(today),
               now.timeIntervalSince(end) >= 14 * 86_400 - 1, progress.trouble[28] == nil { return 28 }
            return progress.trouble[14] == nil ? 14 : nil
        }
        return progress.finished[7] != nil && progress.finished[8] == nil && progress.trouble[7] == nil ? 7 : nil
    }

    /// Today as the course sees it. Debug builds can look ahead with `-letGoDaysAhead 3`.
    static func today() -> String {
        var now = Date()
        #if DEBUG
        now += Double(UserDefaults.standard.integer(forKey: "letGoDaysAhead")) * 86_400
        #endif
        return day(now)
    }

    static func day(_ date: Date, calendar: Calendar = .current) -> String {
        let c = calendar.dateComponents([.year, .month, .day], from: date)
        return String(format: "%04d-%02d-%02d", c.year ?? 0, c.month ?? 0, c.day ?? 0)
    }

    private static func date(_ day: String) -> Date? {
        let formatter = DateFormatter()
        formatter.calendar = Calendar(identifier: .gregorian)
        formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.timeZone = TimeZone(identifier: "UTC")
        formatter.dateFormat = "yyyy-MM-dd"
        return formatter.date(from: day)
    }

    /// Two heavier days in a row: suggest pausing and show where to get help.
    static func shouldSuggestPause(_ progress: Progress) -> Bool {
        let recent = progress.feelings.sorted { $0.key < $1.key }.suffix(2).map(\.value)
        return recent == [.heavier, .heavier]
    }

    /// Negative means less trouble than before starting. It is a change, not proof of an effect.
    static func change(_ progress: Progress, at checkpoint: Int) -> Int? {
        guard let before = progress.trouble[0], let now = progress.trouble[checkpoint] else { return nil }
        return now - before
    }
}
