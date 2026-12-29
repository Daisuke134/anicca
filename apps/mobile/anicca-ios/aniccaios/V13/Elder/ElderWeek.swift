import Foundation

/// Recreate for each request, receipt and use with the current owner's eligibility.
struct ElderWeek {
    private let today: Date
    private let language: String

    // Local day labels are already resolved. Keep arithmetic independent of DST and device settings.
    private static let calendar: Calendar = {
        var calendar = Calendar(identifier: .gregorian)
        calendar.timeZone = TimeZone(secondsFromGMT: 0)!
        return calendar
    }()
    private static let format: DateFormatter = {
        let formatter = DateFormatter()
        formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.calendar = calendar
        formatter.timeZone = calendar.timeZone
        formatter.dateFormat = "yyyy-MM-dd"
        return formatter
    }()

    private static func date(_ day: String) -> Date? {
        guard day.utf8.count == 10, let value = format.date(from: day),
              format.string(from: value) == day else { return nil }
        return value
    }

    init?(day: String, language: String, consent: Bool, automatic: Bool, hard: Bool) {
        guard consent, automatic, !hard, ["ja", "en", "es", "fr", "de", "pt-BR"].contains(language),
              let date = Self.date(day) else { return nil }
        today = date
        self.language = language
    }

    func request(worry: String, utcOffset: Int,
                 practice: (String) -> (minutes: Int?, deeds: Int?, precepts: [Int: Bool])) -> Data? {
        guard ["work", "words", "future", "blame", "sleep", "none"].contains(worry),
              (-840...840).contains(utcOffset) else { return nil }
        var week: [[String: Int?]?] = []
        for delta in -7 ... -1 {
            // yyyy-MM-dd drops the era. Reject a BC start before reading any history.
            guard let date = Self.calendar.date(byAdding: .day, value: delta, to: today),
                  Self.calendar.component(.era, from: date) == 1 else { return nil }
            let day = practice(Self.format.string(from: date))
            guard (0...1440).contains(day.minutes ?? 0), (day.deeds ?? 0) >= 0 else { return nil }
            let deed = day.deeds.map { $0 > 0 ? 1 : 0 }
            let kept = Set(day.precepts.keys) == Set(0..<5) ? day.precepts.values.filter { $0 }.count : nil
            if day.minutes == nil && deed == nil && kept == nil {
                week.append(nil)
            } else {
                week.append(["minutes": day.minutes, "deed": deed, "kept": kept])
            }
        }
        guard week.contains(where: { $0 != nil }) else { return nil }
        return try? JSONSerialization.data(withJSONObject: [
            "language": language, "worry": worry, "hard": false, "utc_offset": utcOffset, "week": week
        ] as [String: Any])
    }

    func accepts(_ reply: Data, requested: ElderWeek, sermons: [String]) -> Bool {
        requested.today == today && requested.language == language && selection(reply, sermons)?.index == 0
    }

    /// Pass the original JSON on every read. Check both the sermon and its closing precept.
    func sermon(in reply: Data, expectedStart: String, sermons: [String], hasAllAudio: (String) -> Bool) -> String? {
        guard let choice = selection(reply, sermons), choice.start == expectedStart,
              hasAllAudio(choice.id) else { return nil }
        return choice.id
    }

    private func selection(_ data: Data, _ sermons: [String]) -> (index: Int, id: String, start: String)? {
        // Foundation collapses duplicate keys. No valid date, language or sermon ID contains a colon.
        guard data.lazy.filter({ $0 == UInt8(ascii: ":") }).count == 3,
              let body = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              body.count == 3, body["language"] as? String == language,
              let start = body["start"] as? String, let date = Self.date(start),
              let ids = body["sermons"] as? [String], ids.count == 7, Set(ids).count == 7,
              ids.allSatisfy(sermons.contains),
              let index = Self.calendar.dateComponents([.day], from: date, to: today).day,
              ids.indices.contains(index) else { return nil }
        return (index, ids[index], start)
    }
}
