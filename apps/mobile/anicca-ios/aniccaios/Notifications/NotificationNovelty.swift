import Foundation
import CryptoKit

/// Per-person 7-day template novelty for notifications.
///
/// Port of the reference rule in `anicca-ops` `team/scripts/notification_novelty.py`
/// (`select_with_novelty`), which implements the recency/novelty penalty in
/// Duolingo's KDD'20 nudge work (Yancey & Settles,
/// https://research.duolingo.com/papers/yancey.kdd20.pdf).
///
/// Why the rule exists: a deterministic template rotation sends one person the
/// same template again inside a week. Measured on production `notification_sent`
/// over 7 days (2026-12-11, team/metrics/NOTIF-OPENED.md) the per-person
/// within-week repeat rate on the only stable identifier the payload carried
/// (`variant`) was 549/813 = 67.5%. The rule keeps per-person memory of the
/// templates already used in the trailing 7 days and advances the scheduler's
/// choice to the first template that person has not seen in that window, with a
/// least-recently-used fallback when the pool cannot satisfy the window.
///
/// Scope note (important): since v1.8.7 the notification *body* is chosen by the
/// backend Manager (`apps/api/src/jobs/problemNudgeApnsSenderJob.js`), so this
/// device-side rule cannot by itself change what a pushed affirmation says. The
/// same rule must wrap the sender's template choice for the pushed text; what
/// this file gives the app is the tested rule, the per-person window state, and
/// the stable template identity the sent/opened events were missing.
enum NotificationNovelty {

    /// Trailing window, in local calendar days, in which a template may not repeat.
    static let windowDays = 7

    // MARK: - Selection

    /// Port of `select_with_novelty`: return the index to use, advancing from
    /// `baseIndex` to the first catalog entry this person has not received in
    /// the trailing window, falling back to least-recently-used on exhaustion.
    ///
    /// - Parameters:
    ///   - baseIndex: the scheduler's own choice (any integer; wrapped into range).
    ///   - catalog: ordered template ids (or quote ids) the caller chooses from.
    ///   - recentTemplates: ids this person received inside the window.
    ///   - lastSentDay: last day index each id was sent to this person (LRU key).
    ///   - currentDay: today's day index (from `NotificationNoveltyHistory.dayIndex`).
    static func selectWithNovelty(
        baseIndex: Int,
        catalog: [String],
        recentTemplates: Set<String>,
        lastSentDay: [String: Int],
        currentDay: Int
    ) -> Int {
        _ = currentDay // kept for signature parity with the reference implementation
        let n = catalog.count
        precondition(n > 0, "selectWithNovelty needs a non-empty catalog")
        let base = ((baseIndex % n) + n) % n
        if !recentTemplates.contains(catalog[base]) { return base }
        if n > 1 {
            for step in 1..<n {
                let index = (base + step) % n
                if !recentTemplates.contains(catalog[index]) { return index }
            }
        }
        // Exhausted: every template is inside the window, so take the one this
        // person saw longest ago. A 200-template pool and <=28 sends/week never
        // reaches this branch; it exists so the rule degrades instead of crashing.
        var bestIndex = base
        var bestDay: Int?
        for (index, template) in catalog.enumerated() {
            let sentDay = lastSentDay[template] ?? -1
            if bestDay == nil || sentDay < bestDay! {
                bestDay = sentDay
                bestIndex = index
            }
        }
        return bestIndex
    }

    /// Selection against a person's full history.
    static func select(
        baseIndex: Int,
        catalog: [String],
        history: NotificationNoveltyHistory,
        currentDay: Int
    ) -> Int {
        selectWithNovelty(
            baseIndex: baseIndex,
            catalog: catalog,
            recentTemplates: history.recentTemplates(currentDay: currentDay),
            lastSentDay: history.lastSentDay,
            currentDay: currentDay
        )
    }
}

// MARK: - Per-person window state

/// One person's template history, measured in local calendar days.
///
/// Days, not hours: the rule is "not again inside the previous 7 days", so a
/// template used at 23:50 is out of the window at 00:10 seven days later.
struct NotificationNoveltyHistory: Equatable, Codable {

    static let windowDays = NotificationNovelty.windowDays

    /// template id -> day index of the last time this person received it.
    private(set) var lastSentDay: [String: Int]

    init(lastSentDay: [String: Int] = [:]) {
        self.lastSentDay = lastSentDay
    }

    /// Absolute day number in the local calendar (era ordinal), so consecutive
    /// local midnights differ by exactly 1 across month, year and DST changes.
    static func dayIndex(for date: Date, calendar: Calendar = .current) -> Int {
        if let ordinal = calendar.ordinality(of: .day, in: .era, for: date) {
            return ordinal
        }
        return Int(floor(date.timeIntervalSince1970 / 86_400))
    }

    /// Templates this person received inside the trailing window.
    func recentTemplates(currentDay: Int) -> Set<String> {
        var recent = Set<String>()
        for (template, day) in lastSentDay {
            let age = currentDay - day
            if age >= 0 && age < Self.windowDays { recent.insert(template) }
        }
        return recent
    }

    mutating func record(templateId: String, day: Int) {
        lastSentDay[templateId] = day
    }

    mutating func record(templateId: String, at date: Date, calendar: Calendar = .current) {
        record(templateId: templateId, day: Self.dayIndex(for: date, calendar: calendar))
    }

    /// Drop entries that can no longer constrain a choice, so the payload stays small.
    mutating func prune(currentDay: Int) {
        lastSentDay = lastSentDay.filter { _, day in
            let age = currentDay - day
            return age >= 0 && age < Self.windowDays
        }
    }

    func pruned(currentDay: Int) -> NotificationNoveltyHistory {
        var copy = self
        copy.prune(currentDay: currentDay)
        return copy
    }
}

// MARK: - Persistence

/// Stores one person's novelty history in the App Group, so the app and the
/// notification service extension read the same window.
struct NotificationNoveltyStore {

    /// App Group shared by the app and `AniccaNotificationService`.
    static let appGroupIdentifier = "group.ai.anicca.app.ios"

    /// Bumped only if the encoding changes; the value is a JSON dictionary.
    static let defaultKey = "anicca.notification.novelty.v1"

    let defaults: UserDefaults
    let key: String

    init(defaults: UserDefaults? = nil, key: String = NotificationNoveltyStore.defaultKey) {
        self.defaults = defaults ?? UserDefaults(suiteName: Self.appGroupIdentifier) ?? .standard
        self.key = key
    }

    func load() -> NotificationNoveltyHistory {
        guard let data = defaults.data(forKey: key),
              let history = try? JSONDecoder().decode(NotificationNoveltyHistory.self, from: data) else {
            return NotificationNoveltyHistory()
        }
        return history
    }

    func save(_ history: NotificationNoveltyHistory) {
        guard let data = try? JSONEncoder().encode(history) else { return }
        defaults.set(data, forKey: key)
    }

    /// Record one delivered template and drop entries that left the window.
    /// A nil template id (payload with no quote id and an empty body) records nothing.
    @discardableResult
    func record(
        templateId: String?,
        at date: Date = Date(),
        calendar: Calendar = .current
    ) -> NotificationNoveltyHistory {
        guard let templateId else { return load() }
        let currentDay = NotificationNoveltyHistory.dayIndex(for: date, calendar: calendar)
        var history = load()
        history.record(templateId: templateId, at: date, calendar: calendar)
        history.prune(currentDay: currentDay)
        save(history)
        return history
    }

    func recentTemplates(at date: Date = Date(), calendar: Calendar = .current) -> Set<String> {
        load().recentTemplates(
            currentDay: NotificationNoveltyHistory.dayIndex(for: date, calendar: calendar)
        )
    }
}

// MARK: - Template identity

/// Stable identity for "the same notification template".
///
/// Production cannot use `nudge_id` (a fresh UUID per send, 813/813 distinct)
/// and `quote_id` is null on every send today, so the only identity the device
/// can derive is the text itself. The quote id is used whenever the payload
/// carries one, so the id becomes catalog-level as soon as the sender starts
/// emitting it; otherwise the normalized body is hashed.
enum NotificationTemplateIdentity {

    static let quotePrefix = "quote:"
    static let bodyPrefix = "body:"

    /// Length of the body hash kept in the id (64-bit prefix: collision risk is
    /// irrelevant for a per-person 200-template pool).
    static let bodyHashLength = 16

    static func templateId(quoteId: String?, body: String) -> String? {
        if let quote = nonEmpty(quoteId) { return quotePrefix + quote }
        let normalized = normalize(body)
        guard !normalized.isEmpty else { return nil }
        return bodyPrefix + String(sha256Hex(normalized).prefix(bodyHashLength))
    }

    /// Case- and whitespace-insensitive form of a notification body. A
    /// paraphrase is deliberately a different template; only formatting noise is
    /// normalized away.
    static func normalize(_ text: String) -> String {
        text.lowercased()
            .split(whereSeparator: { $0.isWhitespace })
            .joined(separator: " ")
    }

    static func sha256Hex(_ text: String) -> String {
        let digest = SHA256.hash(data: Data(text.utf8))
        return digest.map { String(format: "%02x", $0) }.joined()
    }

    static func nonEmpty(_ value: String?) -> String? {
        guard let value else { return nil }
        let trimmed = value.trimmingCharacters(in: .whitespacesAndNewlines)
        return trimmed.isEmpty ? nil : trimmed
    }
}
