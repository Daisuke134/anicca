import Foundation

/// アプリが書いた、水がめと同じ数。書く側は aniccaios/Shared/ElderWidgetStore.swift。
struct ElderCounts {
    var aware = 0, deeds = 0, days = 0
    /// つづく日。前の版が残した記録には、ない。
    var row: Int?
    var done = false

    /// 日付が変わったら、今日の数は0に戻る。つづく日は、休みの札が守る日まで残る。修行した日の合計は残る。
    static func load(on date: Date, from store: UserDefaults = AppGroup.userDefaults) -> ElderCounts {
        guard let saved = store.dictionary(forKey: "elder.widget") else { return ElderCounts() }
        let format = DateFormatter()
        format.calendar = Calendar(identifier: .gregorian)
        format.locale = Locale(identifier: "en_US_POSIX")
        format.dateFormat = "yyyy-MM-dd"
        let day = saved["day"] as? String ?? "", today = day == format.string(from: date)
        let passed = format.date(from: day).flatMap {
            format.calendar.dateComponents([.day], from: $0, to: format.calendar.startOfDay(for: date)).day
        } ?? 0
        return ElderCounts(aware: today ? saved["aware"] as? Int ?? 0 : 0,
                           deeds: today ? saved["deeds"] as? Int ?? 0 : 0,
                           days: saved["days"] as? Int ?? 0,
                           row: (saved["row"] as? Int).map { passed <= saved["stands"] as? Int ?? 0 ? $0 : 0 },
                           done: today && saved["done"] as? Bool == true)
    }
}

/// 朝、昼、夜と、修行した後の顔。時刻の分け方は、アプリの部屋（ElderScene）と同じ。
enum ElderLook: CaseIterable {
    case morning, day, night, done

    init(hour: Int, done: Bool) {
        if done { self = .done; return }
        switch hour {
        case 4..<10: self = .morning
        case 10..<18: self = .day
        default: self = .night
        }
    }

    var face: String {
        switch self {
        case .morning: return "v13-happy"
        case .day: return "v13-blink"
        case .night: return "v13-sleepy"
        case .done: return "v13-laughing"
        }
    }

    /// 後ろに置く部屋の絵。修行した後も、部屋は時刻のまま。
    static func room(hour: Int) -> String {
        switch ElderLook(hour: hour, done: false) {
        case .morning: return "elder-room-morning"
        case .day: return "elder-room-outdoors"
        default: return "elder-room-night"
        }
    }

    /// 次の一日で、顔か日付が変わる時刻。
    static func turns(after now: Date, calendar: Calendar) -> [Date] {
        [0, 4, 10, 18].compactMap {
            calendar.nextDate(after: now, matching: DateComponents(hour: $0, minute: 0), matchingPolicy: .nextTime)
        }.sorted()
    }
}
