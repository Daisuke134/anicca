import EventKit
import UIKit
import UserNotifications

/// 人と会う予定の前に、息をひとつ。メニューで本人が入れた時だけ、予定表を読む。
/// 読むのは、始まる時刻と、ほかに人がいるかと、本人が断ったかだけ。題名も相手も見ない。この端末の外へは送らない。
enum ElderBefore {
    static let prefix = "anicca-before-"
    /// 答えたあとの一言。`prefix` は付けない。押すと、問いではなく、いつものホームが開く。
    static let answered = "anicca-answered-before"
    static let category = "ELDER_BEFORE"
    /// iPhoneが預かる予約は64まで。鐘の予約が59と更新の知らせを使うので、ここは三つまで。
    static let most = 3, lead: TimeInterval = 300

    enum Action: String { case breathed = "ELDER_BEFORE_BREATH", wrong = "ELDER_BEFORE_WRONG" }

    struct Meeting: Equatable { let start: Date }

    private static func key(_ name: String, _ owner: String) -> String {
        "v13.before.\(name)." + DecisionRecordBuilder.sha256Hex(owner)
    }

    @MainActor static var isOn: Bool {
        DecisionRecorder.shared.account().map { UserDefaults.standard.bool(forKey: key("on", $0)) } ?? false
    }

    /// 曜日と時。「いまは違う」と言われた所は、次の週から呼ばない。
    static func slot(_ date: Date, _ calendar: Calendar) -> String {
        "\(calendar.component(.weekday, from: date))-\(calendar.component(.hour, from: date))"
    }

    /// 呼ぶ時刻。朝7時から夜9時まで、一日に一度、多くても三つ。
    /// 前に「息をした」と答えた曜日と時は、先に席を取る。「次の月曜も、この時間に来よう」と言ったので、ほかの予定に押し出されない。
    static func calls(_ meetings: [Meeting], muted: Set<String>, kept: Set<String> = [], now: Date, calendar: Calendar) -> [Meeting] {
        var days = Set<Date>()
        let early = meetings.sorted { $0.start < $1.start }
        let first = early.filter { kept.contains(slot($0.start, calendar)) } + early.filter { !kept.contains(slot($0.start, calendar)) }
        return Array(first.filter { meeting in
            let fire = meeting.start.addingTimeInterval(-lead)
            guard fire > now, (7..<21).contains(calendar.component(.hour, from: fire)),
                  !muted.contains(slot(meeting.start, calendar)) else { return false }
            return days.insert(calendar.startOfDay(for: fire)).inserted
        }.prefix(most)).sorted { $0.start < $1.start }
    }

    /// 入れる時だけ、予定表の許可を聞く。断られたら、入らない。
    @MainActor static func set(_ on: Bool) async -> Bool {
        guard let owner = DecisionRecorder.shared.account() else { return false }
        guard on else {
            UserDefaults.standard.set(false, forKey: key("on", owner))
            await plan()
            return false
        }
        let store = EKEventStore()
        let allowed: Bool
        if #available(iOS 17.0, *) {
            allowed = (try? await store.requestFullAccessToEvents()) ?? false
        } else {
            allowed = (try? await store.requestAccess(to: .event)) ?? false
        }
        guard allowed, owner == DecisionRecorder.shared.account(),
              await NotificationScheduler.shared.requestAuthorizationIfNeeded() else { return false }
        UserDefaults.standard.set(true, forKey: key("on", owner))
        await plan()
        return true
    }

    /// 本人が「行かない」と答えた予定。ほかの人の返事は見ない。
    private static func declined(_ event: EKEvent) -> Bool {
        event.attendees?.contains { $0.isCurrentUser && $0.participantStatus == .declined } ?? false
    }

    private static var mayRead: Bool {
        let status = EKEventStore.authorizationStatus(for: .event)
        if #available(iOS 17.0, *) { return status == .fullAccess }
        return status == .authorized
    }

    @MainActor private static var planning = false
    @MainActor private static var again = false

    /// 開くたびに、次の八日を予約し直す。同じ曜日の同じ時が、一つ入る長さ。重なって呼ばれたら、終わってからもう一度だけ。同じ予定で二度鳴らさない。
    @MainActor static func plan() async {
        guard !planning else { again = true; return }
        planning = true
        defer { planning = false }
        repeat {
            again = false
            await replan()
        } while again
    }

    @MainActor private static func replan() async {
        let center = UNUserNotificationCenter.current()
        let old = await center.pendingNotificationRequests().map(\.identifier).filter { $0.hasPrefix(prefix) }
        if !old.isEmpty { center.removePendingNotificationRequests(withIdentifiers: old) }
        guard isOn, !ReminderPlanner.isPaused, mayRead, let owner = DecisionRecorder.shared.account(),
              let line = ElderScript.notice("bell.before") else { return }
        let now = Date(), calendar = Calendar.current, store = EKEventStore()
        guard let end = calendar.date(byAdding: .day, value: 8, to: now) else { return }
        let found = store.events(matching: store.predicateForEvents(withStart: now, end: end, calendars: nil))
            .filter { !$0.isAllDay && $0.status != .canceled && $0.hasAttendees && !declined($0) }
            .compactMap { event in event.startDate.map { Meeting(start: $0) } }
        let muted = Set(UserDefaults.standard.stringArray(forKey: key("muted", owner)) ?? [])
        let kept = Set(UserDefaults.standard.stringArray(forKey: key("kept", owner)) ?? [])
        for meeting in calls(found, muted: muted, kept: kept, now: now, calendar: calendar) {
            // 待つ間に切られたり、人が替わったりしたら、足さない。
            guard !again, isOn, owner == DecisionRecorder.shared.account() else { return }
            let content = UNMutableNotificationContent()
            content.title = L10n.t("アニッチャ", "Anicca", ko: "아니짜")
            content.subtitle = ElderScript.ui("before.why").replacingOccurrences(of: "{time}", with: ElderPath.clock(
                calendar.component(.hour, from: meeting.start) * 60 + calendar.component(.minute, from: meeting.start)))
            content.body = line.text
            content.sound = ReminderPlanner.bellSound
            content.categoryIdentifier = category
            content.userInfo = ["slot": slot(meeting.start, calendar), "start": meeting.start.timeIntervalSince1970]
            var parts = calendar.dateComponents([.year, .month, .day, .hour, .minute], from: meeting.start.addingTimeInterval(-lead))
            parts.timeZone = calendar.timeZone
            try? await center.add(UNNotificationRequest(identifier: prefix + String(Int(meeting.start.timeIntervalSince1970)), content: content,
                                                        trigger: UNCalendarNotificationTrigger(dateMatching: parts, repeats: false)))
        }
    }

    /// 答えた予定の、曜日と時、始まる時刻。前の版で予約した分には時刻がないので、届いた時から出す。
    private static func place(_ response: UNNotificationResponse) -> (String, Date)? {
        let info = response.notification.request.content.userInfo
        guard let slot = info["slot"] as? String else { return nil }
        return (slot, (info["start"] as? TimeInterval).map { Date(timeIntervalSince1970: $0) } ?? response.notification.date.addingTimeInterval(lead))
    }

    /// 来週の同じ曜日、同じ時の予定を、ほんとうに予約できているか。できていない約束は言わない。
    @MainActor private static func isPlanned(_ slot: String, after start: Date) async -> Bool {
        await UNUserNotificationCenter.current().pendingNotificationRequests().contains {
            $0.identifier.hasPrefix(prefix) && $0.content.userInfo["slot"] as? String == slot
                && ($0.content.userInfo["start"] as? TimeInterval ?? 0) > start.timeIntervalSince1970 + 86_400
        }
    }

    /// 答えたあとの、長老の一言。アプリは開かず、音も鳴らさない。
    @MainActor private static func tell(_ id: String, day start: Date) async {
        let day = DateFormatter()
        day.locale = Locale(identifier: L10n.lang)
        day.dateFormat = "EEEE"
        let content = UNMutableNotificationContent()
        content.title = L10n.t("アニッチャ", "Anicca", ko: "아니짜")
        content.body = ElderScript.ui(id).replacingOccurrences(of: "{day}", with: day.string(from: start))
        try? await UNUserNotificationCenter.current().add(UNNotificationRequest(identifier: answered, content: content, trigger: nil))
    }

    /// 「息をした」は気づき一つで、その曜日のその時に、また来る。「いまは違う」は、そこを、もう呼ばない。
    @MainActor static func answer(_ response: UNNotificationResponse) async {
        switch Action(rawValue: response.actionIdentifier) {
        case .breathed:
            if ElderRecord.practice({ $0.aware = min(999, ($0.aware ?? 0) + 1) }) { ElderRecord.rememberMoment(own: false) }
            V13Analytics.practiced(.aware, by: "bell")
            guard let owner = DecisionRecorder.shared.account(), let (slot, start) = place(response) else { return }
            let kept = UserDefaults.standard.stringArray(forKey: key("kept", owner)) ?? []
            if !kept.contains(slot) { UserDefaults.standard.set(kept + [slot], forKey: key("kept", owner)) }
            await plan()
            await tell(await isPlanned(slot, after: start) ? "before.again" : "before.noticed", day: start)
        case .wrong:
            guard let owner = DecisionRecorder.shared.account(), let (slot, start) = place(response) else { return }
            let muted = UserDefaults.standard.stringArray(forKey: key("muted", owner)) ?? []
            if !muted.contains(slot) { UserDefaults.standard.set(muted + [slot], forKey: key("muted", owner)) }
            UserDefaults.standard.set((UserDefaults.standard.stringArray(forKey: key("kept", owner)) ?? []).filter { $0 != slot }, forKey: key("kept", owner))
            await plan()
            await tell("before.mute", day: start)
        case nil:
            guard response.actionIdentifier == UNNotificationDefaultActionIdentifier else { return }
            ReminderPlanner.openedInUse = UIApplication.shared.applicationState == .active
            ReminderPlanner.openedWord = response.notification.request.content.body
            NotificationCenter.default.post(name: ReminderPlanner.openChat, object: nil)
        }
    }
}
