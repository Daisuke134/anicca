import UIKit
import UserNotifications
import OSLog
import BackgroundTasks
import RevenueCat

class AppDelegate: NSObject, UIApplicationDelegate, UNUserNotificationCenterDelegate {

    func application(_ application: UIApplication, didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]? = nil) -> Bool {
        let proxy = Bundle.main.object(forInfoDictionaryKey: "ANICCA_PROXY_BASE_URL") as? String ?? "nil"
        print("ANICCA_PROXY_BASE_URL =", proxy)

        let resetFlag = (Bundle.main.object(forInfoDictionaryKey: "RESET_ON_LAUNCH") as? NSString)?.boolValue == true
        let shouldReset = resetFlag || ProcessInfo.processInfo.arguments.contains("-resetOnLaunch")
        if shouldReset {
            UserDefaults.standard.removePersistentDomain(forName: Bundle.main.bundleIdentifier ?? "")
            UserDefaults.standard.synchronize()
            AppState.shared.resetState()
        }

        _ = PracticeSync.shared
        UNUserNotificationCenter.current().delegate = self
        NotificationScheduler.shared.registerCategories()
        SubscriptionManager.shared.configure()

        // Mixpanelは常に初期化（ファーストパーティAnalytics、IDFAを使用しない）
        AnalyticsManager.shared.configure()
        let analyticsUserID = SubscriptionManager.shared.isConfigured ? Purchases.shared.appUserID : nil
        if let analyticsUserID { AnalyticsManager.shared.identify(userId: analyticsUserID) }

        AnalyticsManager.shared.beginLaunchMeasurement()
        V13Analytics.recordFirstObservedOpen()
        let launchEnvironment = Task { @MainActor in
            await AnalyticsManager.shared.resolveStoreEnvironment()
        }

        // ASA Attribution取得 → app_opened トラック（この順序が重要）
        Task {
            await ASAAttributionManager.shared.fetchAttributionIfNeeded()
            await launchEnvironment.value
            AnalyticsManager.shared.track(.appOpened)
        }

        Task {
            // The elder's bells are made on this phone (ReminderPlanner). This only takes the phone off the server's old pushes.
            await registerForRemoteIfAuthorized()
            await SubscriptionManager.shared.refreshOfferings()
            await AuthHealthCheck.shared.warmBackend()
        }
        return true
    }

    func applicationDidBecomeActive(_ application: UIApplication) {
        AnalyticsManager.shared.resumeCurrentScreenVisit()
        // 鐘は端末が作る。ホームの表示を待たず、前に出るたびに予約を作り直す。
        Task { @MainActor in ReminderPlanner.scheduleNextDays() }
        // Distinct open days for post-value App Store review prompts.
        Task { @MainActor in
            ReviewPromptCoordinator.shared.recordAppOpen()
            for notification in await UNUserNotificationCenter.current().deliveredNotifications() {
                recordDeliveredNotification(notification)
            }
            DecisionPointRecorder.shared.recordAppOpened()
        }
        // If the first try did not reach the server, try again. Otherwise this only keeps the phone off.
        Task { await registerForRemoteIfAuthorized() }
    }

    func applicationDidEnterBackground(_ application: UIApplication) {
        // Onboarding abandonment is recorded before the visit is
        // suspended: suspending alone never produced an exit, so the
        // step a person left at was undeterminable. The tracker inside
        // AnalyticsManager dedupes this against OnboardingFlowView's
        // scenePhase firing of the same transition (one event per step).
        AnalyticsManager.shared.trackOnboardingAbandonedIfNeeded()
        AnalyticsManager.shared.suspendCurrentScreenVisit()
    }

    /// One registration in a phone's life, and only after alert authorization. The token is sent to the backend by
    /// `didRegisterForRemoteNotificationsWithDeviceToken`, and the phone then leaves the server's pushes.
    private func registerForRemoteIfAuthorized() async {
        let authorized = await NotificationScheduler.shared.isAuthorizedForAlerts()
        if authorized {
            await MainActor.run {
                // 起動のたびに登録し直すと、サーバーの古い知らせがまた届く。番号をまだ届けていない人だけ一度登録し、ほかは外す。
                PushTokenService.shared.settle()
            }
        }
    }

    func userNotificationCenter(_ center: UNUserNotificationCenter, willPresent notification: UNNotification, withCompletionHandler completionHandler: @escaping (UNNotificationPresentationOptions) -> Void) {
        // T1207-0945: notification_received with the notification_sent key set
        // (notification_id, category, slot …), to PostHog and Mixpanel.
        // T1212-0945: state the app build and the stable template_id, and record
        // the template in this person's 7-day novelty window.
        NotificationEngagementTracker.captureReceived(
            notification,
            distinctId: postHogDistinctId,
            appVersion: AppConfig.appVersion,
            appBuild: AppConfig.appBuild
        )
        // Phase 1 decision-point record: foreground receipt = delivered.
        Task { @MainActor in
            recordDeliveredNotification(notification)
            NotificationScheduler.shared.recordDeliveredTemplate(
                NotificationScheduler.shared.templateId(for: notification.request.content)
            )
        }
        if #available(iOS 14.0, *) {
            completionHandler([.banner, .list, .sound])
        } else {
            completionHandler([.alert, .sound])
        }
    }

    func userNotificationCenter(_ center: UNUserNotificationCenter, didReceive response: UNNotificationResponse, withCompletionHandler completionHandler: @escaping () -> Void) {
        let content = response.notification.request.content
        let quoteID = content.userInfo["quoteId"] as? String
        let alertBody = content.body
        let isDismiss = response.actionIdentifier == UNNotificationDismissActionIdentifier ||
            response.actionIdentifier == NotificationScheduler.Action.dismissAll.rawValue
        let deliveryId = content.userInfo["delivery_id"] as? String ?? content.userInfo["messageId"] as? String ?? response.notification.request.identifier

        Task { @MainActor in
            recordDeliveredNotification(response.notification)
            NotificationScheduler.shared.recordDeliveredTemplate(
                NotificationScheduler.shared.templateId(for: content)
            )
            DecisionPointRecorder.shared.recordNotificationOutcome(
                deliveryId: deliveryId,
                messageId: quoteID,
                outcome: isDismiss ? "skipped" : "opened"
            )
            if !isDismiss {
                DecisionPointRecorder.shared.recordResponse(deliveryId: deliveryId, event: .appOpened)
                // Ported from anicca-products #1013: full notification_opened
                // payload with the notification_sent key set (join on delivery_id).
                NotificationEngagementTracker.captureOpened(
                    response,
                    dismissAllActionIdentifier: NotificationScheduler.Action.dismissAll.rawValue,
                    distinctId: postHogDistinctId,
                    appVersion: AppConfig.appVersion,
                    appBuild: AppConfig.appBuild
                )
                let id = response.notification.request.identifier
                if id.hasPrefix(ElderBefore.prefix) {
                    await ElderBefore.answer(response)
                } else if ReminderPlanner.owns(id) {
                    let action = ReminderPlanner.BellAction(rawValue: response.actionIdentifier)
                    let inUse = UIApplication.shared.applicationState == .active
                    let work = (content.userInfo[ReminderPlanner.workKey] as? String).flatMap(ElderCall.Work.init)
                    await ReminderPlanner.answerBell(action, id: id, text: alertBody, title: content.title, work: work,
                                                     deliveredAt: response.notification.date)
                    if response.actionIdentifier == UNNotificationDefaultActionIdentifier || action?.opens == true,
                       ReminderPlanner.consumeChatReturn(id) {
                        ReminderPlanner.openedAway = content.categoryIdentifier.hasPrefix(ReminderPlanner.awayCategory)
                        ReminderPlanner.openedInUse = inUse
                        ReminderPlanner.openedWork = work
                        ReminderPlanner.openedID = id
                        ReminderPlanner.openedWord = alertBody
                        NotificationCenter.default.post(name: ReminderPlanner.openChat, object: nil)
                    }
                } else if id != ElderBefore.answered {   // the elder's answer after a meeting's bell: home is enough
                    QuoteNavigationCoordinator.shared.request(quoteID: quoteID, alertBody: alertBody, deliveryId: deliveryId)
                }
            }
            completionHandler()
        }
    }

    /// PostHog person id for the two notification-engagement events.
    ///
    /// T1213-0945: the backend's `notification_sent` is captured under the server
    /// profile UUID (`profiles.id`). Once the push registration returns it,
    /// `PostHogIdentity` uses that same id as the distinct_id (and merges the prior
    /// anonymous id into it), so opens join sends per person. Until then it falls
    /// back to the RevenueCat app user id / device id, so an event is never dropped.
    @MainActor
    private var postHogDistinctId: String {
        PostHogIdentity.distinctId
    }

    @MainActor
    private func recordDeliveredNotification(_ notification: UNNotification) {
        let userInfo = notification.request.content.userInfo
        let deliveryId = userInfo["delivery_id"] as? String ?? userInfo["messageId"] as? String ?? notification.request.identifier
        let decision = userInfo["decision_point"] as? [String: Any]
        let stimulus = decision?["stimulus"] as? [String: Any]
        let messageId = userInfo["quoteId"] as? String ?? stimulus?["message_id"] as? String
        DecisionPointRecorder.shared.recordNotificationAssignment(userInfo: userInfo, deliveryId: deliveryId)
        DecisionPointRecorder.shared.recordDelivery(
            deliveryId: deliveryId, messageId: messageId ?? "unavailable",
            source: "notification", userInfo: userInfo, at: notification.date
        )
        DecisionPointRecorder.shared.recordNotificationOutcome(
            deliveryId: deliveryId, messageId: messageId, outcome: "delivered", at: notification.date
        )
    }

    // MARK: - APNs registration

    func application(_ application: UIApplication, didRegisterForRemoteNotificationsWithDeviceToken deviceToken: Data) {
        Task { await PushTokenService.shared.register(deviceToken: deviceToken) }
    }

    func application(_ application: UIApplication, didFailToRegisterForRemoteNotificationsWithError error: Error) {
        // The elder's bells are local, so nothing is lost here. The next launch tries once more.
        print("APNs registration failed: \(error)")
        Task { @MainActor in
            AnalyticsManager.shared.track(.notificationRegistrationResult, properties: [
                "result": "failed",
                "source": "apns",
                "error_code": String((error as NSError).code),
            ])
        }
    }
}
