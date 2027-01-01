import EventKit
import UIKit
import UserNotifications

/// 人と会う予定の前に、息をひとつ。メニューで本人が入れた時だけ、予定表を読む。
/// 読むのは、始まる時刻と、ほかに人がいるかと、本人が断ったかだけ。題名も相手も見ない。この端末の外へは送らない。
enum ElderBefore {
    static let prefix = "anicca-before-"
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
    static func calls(_ meetings: [Meeting], muted: Set<String>, now: Date, calendar: Calendar) -> [Meeting] {
        var days = Set<Date>()
        return Array(meetings.sorted { $0.start < $1.start }.filter { meeting in
            let fire = meeting.start.addingTimeInterval(-lead)
            guard fire > now, (7..<21).contains(calendar.component(.hour, from: fire)),
                  !muted.contains(slot(meeting.start, calendar)) else { return false }
            return days.insert(calendar.startOfDay(for: fire)).inserted
        }.prefix(most))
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

    /// 開くたびに、次の七日を予約し直す。重なって呼ばれたら、終わってからもう一度だけ。同じ予定で二度鳴らさない。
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
        guard let end = calendar.date(byAdding: .day, value: 7, to: now) else { return }
        let found = store.events(matching: store.predicateForEvents(withStart: now, end: end, calendars: nil))
            .filter { !$0.isAllDay && $0.status != .canceled && $0.hasAttendees && !declined($0) }
            .compactMap { event in event.startDate.map { Meeting(start: $0) } }
        let muted = Set(UserDefaults.standard.stringArray(forKey: key("muted", owner)) ?? [])
        for meeting in calls(found, muted: muted, now: now, calendar: calendar) {
            // 待つ間に切られたり、人が替わったりしたら、足さない。
            guard !again, isOn, owner == DecisionRecorder.shared.account() else { return }
            let content = UNMutableNotificationContent()
            content.title = L10n.t("アニッチャ", "Anicca", ko: "아니짜")
            content.subtitle = ElderScript.ui("before.why").replacingOccurrences(of: "{time}", with: ElderPath.clock(
                calendar.component(.hour, from: meeting.start) * 60 + calendar.component(.minute, from: meeting.start)))
            content.body = line.text
            content.sound = ReminderPlanner.bellSound
            content.categoryIdentifier = category
            content.userInfo = ["slot": slot(meeting.start, calendar)]
            var parts = calendar.dateComponents([.year, .month, .day, .hour, .minute], from: meeting.start.addingTimeInterval(-lead))
            parts.timeZone = calendar.timeZone
            try? await center.add(UNNotificationRequest(identifier: prefix + String(Int(meeting.start.timeIntervalSince1970)), content: content,
                                                        trigger: UNCalendarNotificationTrigger(dateMatching: parts, repeats: false)))
        }
    }

    /// 「息をした」は気づき一つ。「いまは違う」は、その曜日のその時を、もう呼ばない。
    @MainActor static func answer(_ response: UNNotificationResponse) async {
        switch Action(rawValue: response.actionIdentifier) {
        case .breathed:
            if ElderRecord.practice({ $0.aware = min(999, ($0.aware ?? 0) + 1) }) { ElderRecord.rememberMoment(own: false) }
            V13Analytics.practiced(.aware, by: "bell")
        case .wrong:
            guard let owner = DecisionRecorder.shared.account(),
                  let slot = response.notification.request.content.userInfo["slot"] as? String else { return }
            let muted = UserDefaults.standard.stringArray(forKey: key("muted", owner)) ?? []
            if !muted.contains(slot) { UserDefaults.standard.set(muted + [slot], forKey: key("muted", owner)) }
            await plan()
        case nil:
            guard response.actionIdentifier == UNNotificationDefaultActionIdentifier else { return }
            ReminderPlanner.openedInUse = UIApplication.shared.applicationState == .active
            ReminderPlanner.openedWord = response.notification.request.content.body
            NotificationCenter.default.post(name: ReminderPlanner.openChat, object: nil)
        }
    }
}
