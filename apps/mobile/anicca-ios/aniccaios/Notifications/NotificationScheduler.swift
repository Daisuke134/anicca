import Foundation
import UserNotifications
import OSLog

/// 通知スケジューラ（スリム版）
/// - 認証リクエスト
/// - カテゴリ登録
/// - サーバー駆動型Nudge通知
@MainActor
final class NotificationScheduler {
    static let shared = NotificationScheduler()

    enum Category: String {
        case nudge = "NUDGE"
    }

    enum Action: String {
        case startConversation = "START_CONVERSATION"
        case dismissAll = "DISMISS_ALL"
    }

    private let center = UNUserNotificationCenter.current()
    private let logger = Logger(subsystem: "com.anicca.ios", category: "NotificationScheduler")

    /// Per-person 7-day template memory, shared with the notification service
    /// extension through the App Group (see `NotificationNoveltyStore`).
    let noveltyStore = NotificationNoveltyStore()

    private(set) var observedAuthorizationStatus = "unknown"
    private(set) var authorizationObservedAt: Date?

    private init() {}

    private func observeAuthorization(_ settings: UNNotificationSettings) {
        switch settings.authorizationStatus {
        case .notDetermined: observedAuthorizationStatus = "not_determined"
        case .denied: observedAuthorizationStatus = "denied"
        case .authorized: observedAuthorizationStatus = "authorized"
        case .provisional: observedAuthorizationStatus = "provisional"
        case .ephemeral: observedAuthorizationStatus = "ephemeral"
        @unknown default: observedAuthorizationStatus = "unknown"
        }
        authorizationObservedAt = Date()
    }

    // MARK: - Localization Helper

    private func localizedString(_ key: String, comment: String = "") -> String {
        let language = AppState.shared.userProfile.preferredLanguage
        guard let path = Bundle.main.path(forResource: language.rawValue, ofType: "lproj"),
              let bundle = Bundle(path: path) else {
            return NSLocalizedString(key, comment: comment)
        }
        return NSLocalizedString(key, tableName: nil, bundle: bundle, value: key, comment: comment)
    }

    // MARK: - Authorization

    @discardableResult
    func requestAuthorization() async -> Bool {
        do {
            var options: UNAuthorizationOptions = [.alert, .sound, .badge]
            if #available(iOS 15.0, *) {
                options.insert(.timeSensitive)
            }
            let notificationsGranted = try await center.requestAuthorization(options: options)
            observeAuthorization(await center.notificationSettings())
            return notificationsGranted
        } catch {
            logger.error("Notification authorization error: \(error.localizedDescription, privacy: .public)")
            return false
        }
    }

    @discardableResult
    func requestAuthorizationIfNeeded() async -> Bool {
        let settings = await center.notificationSettings()
        observeAuthorization(settings)
        switch settings.authorizationStatus {
        case .notDetermined:
            return await requestAuthorization()
        case .authorized, .provisional, .ephemeral:
            return true
        default:
            return false
        }
    }

    func isAuthorizedForAlerts() async -> Bool {
        let settings = await center.notificationSettings()
        observeAuthorization(settings)
        switch settings.authorizationStatus {
        case .authorized, .provisional, .ephemeral:
            return true
        default:
            return false
        }
    }

    // MARK: - Categories

    func registerCategories() {
        let start = UNNotificationAction(
            identifier: Action.startConversation.rawValue,
            title: localizedString("notification_action_start_conversation"),
            options: [.foreground]
        )

        let dismiss = UNNotificationAction(
            identifier: Action.dismissAll.rawValue,
            title: localizedString("notification_action_dismiss"),
            options: [.destructive]
        )

        let nudgeCategory = UNNotificationCategory(
            identifier: Category.nudge.rawValue,
            actions: [start, dismiss],
            intentIdentifiers: [],
            options: [.customDismissAction]
        )

        let problemNudgeCategory = UNNotificationCategory(
            identifier: ProblemNotificationScheduler.Category.problemNudge.rawValue,
            actions: [start, dismiss],
            intentIdentifiers: [],
            options: [.customDismissAction]
        )

        // 長老の鐘。「いま、気づいた」はアプリを開かずに一回と数える。
        let bell = UNNotificationCategory(
            identifier: ReminderPlanner.bellCategory,
            actions: [
                UNNotificationAction(identifier: ReminderPlanner.BellAction.noticed.rawValue, title: ElderScript.ui("aware")),
                UNNotificationAction(identifier: ReminderPlanner.BellAction.later.rawValue, title: ElderScript.ui("later"))
            ],
            intentIdentifiers: [],
            options: [.customDismissAction]
        )

        func action(_ action: ReminderPlanner.BellAction, _ title: String) -> UNNotificationAction {
            UNNotificationAction(identifier: action.rawValue, title: ElderScript.ui(title), options: action.opens ? [.foreground] : [])
        }
        func category(_ id: String, _ actions: [UNNotificationAction]) -> UNNotificationCategory {
            UNNotificationCategory(identifier: id, actions: actions, intentIdentifiers: [], options: [.customDismissAction])
        }
        let back = action(.back, "home.back")

        // 予定の前の声かけ。どちらも、アプリを開かずに答えられる。
        let before = UNNotificationCategory(
            identifier: ElderBefore.category,
            actions: [
                UNNotificationAction(identifier: ElderBefore.Action.breathed.rawValue, title: ElderScript.ui("before.breathed")),
                UNNotificationAction(identifier: ElderBefore.Action.wrong.rawValue, title: ElderScript.ui("before.wrong"))
            ],
            intentIdentifiers: [],
            options: [.customDismissAction]
        )

        center.setNotificationCategories([nudgeCategory, problemNudgeCategory, bell, before,
                                          category(ReminderPlanner.deedCategory, [action(.show, "trydeed"), action(.later, "later")]),
                                          category(ReminderPlanner.awayCategory, [back, action(.fewer, "fewer")]),
                                          category(ReminderPlanner.lateAwayCategory, [back])])
    }

    // v1.8.7: local daily-affirmation scheduling removed. Affirmations are delivered
    // remotely via APNs (backend), so there is no on-device scheduling here.

    // MARK: - Template novelty (7-day no-repeat, T1212-0945)

    /// The stable template id of a delivered notification: the payload's quote id
    /// when present, else a hash of the body. `quote_id` is null on every send
    /// today, so the body hash is what makes the repeat rate measurable at all.
    func templateId(for content: UNNotificationContent) -> String? {
        NotificationTemplateIdentity.templateId(
            quoteId: NotificationEngagementTracker.nonEmpty(content.userInfo["quoteId"]),
            body: content.body
        )
    }

    /// Record one delivered template into this person's 7-day window.
    /// Called from the notification delegate (foreground presentation and taps).
    @discardableResult
    func recordDeliveredTemplate(
        _ templateId: String?,
        now: Date = Date(),
        calendar: Calendar = .current
    ) -> NotificationNoveltyHistory {
        noveltyStore.record(templateId: templateId, at: now, calendar: calendar)
    }

    /// Templates this person received inside the trailing 7 days.
    func recentTemplateIds(now: Date = Date(), calendar: Calendar = .current) -> Set<String> {
        noveltyStore.recentTemplates(at: now, calendar: calendar)
    }

    /// Apply the 7-day no-repeat rule to a scheduler choice over `catalog`.
    /// Advance from the scheduler's own index to the first template not in this
    /// person's window; least-recently-used when the pool cannot satisfy it.
    func selectNovelIndex(
        baseIndex: Int,
        catalog: [String],
        now: Date = Date(),
        calendar: Calendar = .current
    ) -> Int {
        let currentDay = NotificationNoveltyHistory.dayIndex(for: now, calendar: calendar)
        return NotificationNovelty.select(
            baseIndex: baseIndex,
            catalog: catalog,
            history: noveltyStore.load(),
            currentDay: currentDay
        )
    }
}
