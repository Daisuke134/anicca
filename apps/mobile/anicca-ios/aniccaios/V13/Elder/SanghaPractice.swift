import Foundation

/// Pure domain models for Buddhist "Sit Together" (Insight Timer pattern) and
/// "Friend Streak" (Duolingo Friend Streak pattern, max 5 friends, mutual daily practice).
/// No networking, no UI, no UserDefaults here so every rule is deterministically testable.
struct FriendStreak: Codable, Equatable, Identifiable {
    enum TodayState: Equatable {
        case bothDone
        case waitingOnFriend
        case waitingOnMe
        case openToday
    }

    struct Summary: Equatable {
        let current: Int
        let longest: Int
        let iDoneToday: Bool
        let friendDoneToday: Bool
        let bothDoneToday: Bool
        let state: TodayState
        let rejoicedToday: Bool
        let nudgedToday: Bool
    }

    let id: String
    var displayName: String
    let connectedAt: Date
    var myCompletedDays: Set<String>
    var friendCompletedDays: Set<String>
    var lastRejoicedDay: String?
    var lastNudgedDay: String?

    func summary(today: String) -> Summary {
        let shared = myCompletedDays.intersection(friendCompletedDays)
        let iDone = myCompletedDays.contains(today)
        let friendDone = friendCompletedDays.contains(today)
        let bothDone = iDone && friendDone

        let state: TodayState
        switch (iDone, friendDone) {
        case (true, true): state = .bothDone
        case (true, false): state = .waitingOnFriend
        case (false, true): state = .waitingOnMe
        case (false, false): state = .openToday
        }

        let current = SanghaCivilDay.currentStreak(in: shared, today: today)
        let longest = SanghaCivilDay.longestStreak(in: shared, through: today)

        return Summary(
            current: current,
            longest: longest,
            iDoneToday: iDone,
            friendDoneToday: friendDone,
            bothDoneToday: bothDone,
            state: state,
            rejoicedToday: lastRejoicedDay == today,
            nudgedToday: lastNudgedDay == today
        )
    }
}

struct FriendStreakBoard: Codable, Equatable {
    /// Faithful to Duolingo Friend Streak: up to 5 simultaneous shared streaks.
    static let maxFriends = 5
    static let maxNameLength = 24
    static let codeAlphabet = Array("ABCDEFGHJKLMNPQRSTUVWXYZ23456789")

    enum AddResult: Equatable {
        case added(FriendStreak)
        case updated(FriendStreak)
        case invalidCode
        case selfCode
        case full
    }

    let myCode: String
    var myName: String
    var friends: [FriendStreak]
    var togetherSitsCount: Int
    var lastTogetherSitDay: String?

    init(
        myCode: String,
        myName: String = "",
        friends: [FriendStreak] = [],
        togetherSitsCount: Int = 0,
        lastTogetherSitDay: String? = nil
    ) {
        self.myCode = Self.normalizeCode(myCode) ?? Self.generateCode()
        self.myName = Self.sanitizeName(myName)
        self.friends = Array(friends.prefix(Self.maxFriends))
        self.togetherSitsCount = max(0, togetherSitsCount)
        self.lastTogetherSitDay = lastTogetherSitDay
    }

    var remainingSlots: Int { max(0, Self.maxFriends - friends.count) }
    var isFull: Bool { friends.count >= Self.maxFriends }

    static func generateCode(using generator: () -> Int = { Int.random(in: 0..<codeAlphabet.count) }) -> String {
        String((0..<6).map { _ in codeAlphabet[abs(generator()) % codeAlphabet.count] })
    }

    static func normalizeCode(_ raw: String) -> String? {
        let trimmed = raw.trimmingCharacters(in: .whitespacesAndNewlines).uppercased()
        let stripped = trimmed.hasPrefix("ANICCA-") ? String(trimmed.dropFirst(7)) : trimmed
        let filtered = stripped.filter { $0.isASCII && ($0.isLetter || $0.isNumber) }
        guard (4...12).contains(filtered.count) else { return nil }
        return filtered
    }

    static func sanitizeName(_ raw: String) -> String {
        let collapsed = raw
            .trimmingCharacters(in: .whitespacesAndNewlines)
            .replacingOccurrences(of: "\n", with: " ")
        return String(collapsed.prefix(maxNameLength))
    }

    static func formattedCode(_ code: String) -> String {
        "ANICCA-\(code)"
    }

    @discardableResult
    mutating func addOrUpdateFriend(
        rawCode: String,
        name: String = "",
        friendDoneDay: String? = nil,
        myDoneDay: String? = nil,
        now: Date = Date()
    ) -> AddResult {
        guard let code = Self.normalizeCode(rawCode) else { return .invalidCode }
        if code == myCode { return .selfCode }
        let cleanName = Self.sanitizeName(name)

        if let idx = friends.firstIndex(where: { $0.id == code }) {
            if !cleanName.isEmpty { friends[idx].displayName = cleanName }
            if let day = friendDoneDay, SanghaCivilDay.isValid(day) {
                friends[idx].friendCompletedDays.insert(day)
            }
            if let day = myDoneDay, SanghaCivilDay.isValid(day) {
                friends[idx].myCompletedDays.insert(day)
            }
            return .updated(friends[idx])
        }

        guard friends.count < Self.maxFriends else { return .full }
        var myDays: Set<String> = []
        var friendDays: Set<String> = []
        if let day = myDoneDay, SanghaCivilDay.isValid(day) { myDays.insert(day) }
        if let day = friendDoneDay, SanghaCivilDay.isValid(day) { friendDays.insert(day) }

        let friend = FriendStreak(
            id: code,
            displayName: cleanName.isEmpty ? Self.formattedCode(code) : cleanName,
            connectedAt: now,
            myCompletedDays: myDays,
            friendCompletedDays: friendDays,
            lastRejoicedDay: nil,
            lastNudgedDay: nil
        )
        friends.append(friend)
        return .added(friend)
    }

    mutating func recordMyPractice(day: String) {
        guard SanghaCivilDay.isValid(day) else { return }
        for index in friends.indices {
            friends[index].myCompletedDays.insert(day)
        }
    }

    @discardableResult
    mutating func recordFriendPractice(code: String, day: String) -> Bool {
        guard SanghaCivilDay.isValid(day),
              let normalized = Self.normalizeCode(code),
              let idx = friends.firstIndex(where: { $0.id == normalized }) else { return false }
        friends[idx].friendCompletedDays.insert(day)
        return true
    }

    @discardableResult
    mutating func markRejoiced(code: String, day: String) -> Bool {
        guard SanghaCivilDay.isValid(day),
              let normalized = Self.normalizeCode(code),
              let idx = friends.firstIndex(where: { $0.id == normalized }) else { return false }
        friends[idx].lastRejoicedDay = day
        return true
    }

    @discardableResult
    mutating func markNudged(code: String, day: String) -> Bool {
        guard SanghaCivilDay.isValid(day),
              let normalized = Self.normalizeCode(code),
              let idx = friends.firstIndex(where: { $0.id == normalized }) else { return false }
        friends[idx].lastNudgedDay = day
        return true
    }

    @discardableResult
    mutating func removeFriend(code: String) -> Bool {
        guard let normalized = Self.normalizeCode(code),
              let idx = friends.firstIndex(where: { $0.id == normalized }) else { return false }
        friends.remove(at: idx)
        return true
    }

    mutating func recordTogetherSit(day: String) {
        guard SanghaCivilDay.isValid(day) else { return }
        togetherSitsCount += 1
        lastTogetherSitDay = day
        recordMyPractice(day: day)
    }
}

/// Civil Gregorian YYYY-MM-DD date arithmetic matching PracticeProgress conventions.
enum SanghaCivilDay {
    private static let calendar: Calendar = {
        var cal = Calendar(identifier: .gregorian)
        cal.timeZone = TimeZone(secondsFromGMT: 0)!
        return cal
    }()

    private static func makeFormatter() -> DateFormatter {
        let formatter = DateFormatter()
        formatter.calendar = calendar
        formatter.timeZone = calendar.timeZone
        formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.dateFormat = "yyyy-MM-dd"
        formatter.isLenient = false
        return formatter
    }

    static func parse(_ key: String) -> Date? {
        guard key.utf8.count == 10 else { return nil }
        let formatter = makeFormatter()
        guard let date = formatter.date(from: key), formatter.string(from: date) == key else { return nil }
        return date
    }

    static func isValid(_ key: String) -> Bool {
        parse(key) != nil
    }

    static func currentStreak(in days: Set<String>, today: String) -> Int {
        guard let todayDate = parse(today) else { return 0 }
        let validDates = Set(days.compactMap(parse).filter { $0 <= todayDate })
        guard !validDates.isEmpty else { return 0 }

        var cursor: Date
        if validDates.contains(todayDate) {
            cursor = todayDate
        } else if let yesterday = calendar.date(byAdding: .day, value: -1, to: todayDate),
                  validDates.contains(yesterday) {
            cursor = yesterday
        } else {
            return 0
        }

        var count = 0
        while validDates.contains(cursor) {
            count += 1
            guard let prev = calendar.date(byAdding: .day, value: -1, to: cursor) else { break }
            cursor = prev
        }
        return count
    }

    static func longestStreak(in days: Set<String>, through today: String) -> Int {
        guard let todayDate = parse(today) else { return 0 }
        let sorted = Set(days.compactMap(parse).filter { $0 <= todayDate }).sorted()
        guard !sorted.isEmpty else { return 0 }

        var best = 1
        var run = 1
        for i in 1..<sorted.count {
            if let expected = calendar.date(byAdding: .day, value: 1, to: sorted[i - 1]),
               expected == sorted[i] {
                run += 1
                best = max(best, run)
            } else {
                run = 1
            }
        }
        return best
    }
}

/// Shareable deep links for Friend Streak invite/check-in and Sit Together.
enum SanghaLink: Equatable {
    case friendInvite(code: String, name: String, day: String?, done: Bool)
    case sitTogether(minutes: Int?)
    case openBoard

    static let storeFallbackURL = "https://aniccaai.com/go/anicca?ct=app_friend_streak"
    static let sitStoreFallbackURL = "https://aniccaai.com/go/anicca?ct=app_sit_together"

    static func inviteURL(code: String, name: String = "", day: String? = nil, done: Bool = false) -> URL? {
        guard let normalized = FriendStreakBoard.normalizeCode(code) else { return nil }
        var components = URLComponents()
        components.scheme = "anicca"
        components.host = "elder"
        components.path = "/sangha"
        var items = [URLQueryItem(name: "code", value: normalized)]
        let cleanName = FriendStreakBoard.sanitizeName(name)
        if !cleanName.isEmpty {
            items.append(URLQueryItem(name: "name", value: cleanName))
        }
        if let day, SanghaCivilDay.isValid(day) {
            items.append(URLQueryItem(name: "day", value: day))
            items.append(URLQueryItem(name: "done", value: done ? "1" : "0"))
        }
        components.queryItems = items
        return components.url
    }

    static func sitURL(minutes: Int) -> URL? {
        let clamped = SitTogetherSchedule.durations.contains(minutes) ? minutes : 5
        var components = URLComponents()
        components.scheme = "anicca"
        components.host = "elder"
        components.path = "/sit-together"
        components.queryItems = [URLQueryItem(name: "min", value: String(clamped))]
        return components.url
    }

    static func parse(_ url: URL) -> SanghaLink? {
        guard url.scheme?.lowercased() == "anicca", url.host?.lowercased() == "elder" else { return nil }
        let route = url.path.trimmingCharacters(in: CharacterSet(charactersIn: "/")).lowercased()
        guard ["sangha", "sit-together", "friend-streak"].contains(route) else { return nil }
        let items = URLComponents(url: url, resolvingAgainstBaseURL: false)?.queryItems ?? []
        let query = Dictionary(items.compactMap { item in item.value.map { (item.name.lowercased(), $0) } },
                               uniquingKeysWith: { _, latest in latest })

        if route == "sit-together" {
            let mins = query["min"].flatMap(Int.init).flatMap { SitTogetherSchedule.durations.contains($0) ? $0 : nil }
            return .sitTogether(minutes: mins)
        }

        if let rawCode = query["code"], let code = FriendStreakBoard.normalizeCode(rawCode) {
            let name = FriendStreakBoard.sanitizeName(query["name"] ?? "")
            let day = query["day"].flatMap { SanghaCivilDay.isValid($0) ? $0 : nil }
            let done = query["done"] == "1" || query["done"]?.lowercased() == "true"
            return .friendInvite(code: code, name: name, day: day, done: done)
        }
        return .openBoard
    }

    /// Parses either a pasted `anicca://elder/sangha?...` URL or a raw code (`ANICCA-XXXXXX` / `XXXXXX`).
    static func parseUserInput(_ input: String) -> (code: String, name: String, day: String?, done: Bool)? {
        let trimmed = input.trimmingCharacters(in: .whitespacesAndNewlines)
        if let url = URL(string: trimmed), case let .friendInvite(code, name, day, done) = parse(url) {
            return (code, name, day, done)
        }
        if let range = trimmed.range(of: "anicca://elder/sangha", options: .caseInsensitive) {
            let tail = String(trimmed[range.lowerBound...]).split(whereSeparator: \.isWhitespace).first.map(String.init) ?? ""
            if let url = URL(string: tail), case let .friendInvite(code, name, day, done) = parse(url) {
                return (code, name, day, done)
            }
        }
        guard let code = FriendStreakBoard.normalizeCode(trimmed) else { return nil }
        return (code, "", nil, false)
    }
}

/// Synchronized half-hourly Sit Together bell slots (Insight Timer / Buddhist Geeks pattern).
enum SitTogetherSchedule {
    static let durations = [1, 5, 10, 15]
    static let defaultDuration = 5

    struct Slot: Equatable {
        let start: Date
        let minutesUntil: Int
    }

    static func nextBell(after now: Date, calendar: Calendar = .current) -> Slot {
        let comps = calendar.dateComponents([.year, .month, .day, .hour, .minute], from: now)
        let minute = comps.minute ?? 0
        let targetMinute = minute < 30 ? 30 : 0
        let hourOffset = minute < 30 ? 0 : 1

        var base = comps
        base.minute = 0
        base.second = 0
        let hourStart = calendar.date(from: base) ?? now
        let next = calendar.date(byAdding: .minute, value: hourOffset * 60 + targetMinute, to: hourStart)
            ?? now.addingTimeInterval(1800)
        let remaining = max(1, Int(ceil(next.timeIntervalSince(now) / 60.0)))
        return Slot(start: next, minutesUntil: remaining)
    }

    static func formattedTime(_ date: Date, locale: Locale = .current) -> String {
        let formatter = DateFormatter()
        formatter.locale = locale
        formatter.dateFormat = "HH:mm"
        return formatter.string(from: date)
    }
}

/// Pure Phoenix / Supabase Realtime presence state tracker.
/// Never invents sitter counts: `.localOnly` is shown whenever no live channel is connected.
struct SitTogetherPresence: Equatable {
    enum Source: Equatable {
        case live(count: Int, rejoicing: Int)
        case localOnly
    }

    private(set) var keys: Set<String> = []
    private(set) var rejoicingCount: Int = 0
    private(set) var connected: Bool = false

    var source: Source {
        guard connected else { return .localOnly }
        return .live(count: max(1, keys.count), rejoicing: rejoicingCount)
    }

    mutating func markConnected() {
        connected = true
    }

    mutating func reset() {
        connected = false
        keys = []
        rejoicingCount = 0
    }

    mutating func applyPresenceState(_ payload: [String: Any]) {
        connected = true
        keys = Set(payload.keys)
    }

    mutating func applyPresenceDiff(_ payload: [String: Any]) {
        connected = true
        if let joins = payload["joins"] as? [String: Any] {
            for key in joins.keys { keys.insert(key) }
        }
        if let leaves = payload["leaves"] as? [String: Any] {
            for key in leaves.keys { keys.remove(key) }
        }
    }

    mutating func recordRejoiceBroadcast() {
        rejoicingCount += 1
    }
}
