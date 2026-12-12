import Foundation
import OSLog
import UserNotifications
import Mixpanel

/// Captures the two push-engagement facts only the device can observe, and
/// sends each to PostHog (project 327882) as well as to this app's Mixpanel
/// stream:
///
///   * `notification_received` — a remote notification reached the app while it
///     was in the foreground (`userNotificationCenter(_:willPresent:)`).
///   * `notification_opened`   — the person tapped or acted on a notification
///     (`userNotificationCenter(_:didReceive:)`). A swipe-away is not an open.
///
/// Ported from anicca-products PR #1013 (merge `f0c54dae`) and extended for
/// T1207-0945: the original stopped at the app's Mixpanel event, which is why
/// PostHog project 327882 had `notification_sent` 115/24h but
/// `notification_opened` 0 and `notification_received` 0 all-time
/// (team/metrics/NOTIF-OPENED.md).
///
/// Server contract: the backend's `notification_sent`
/// (`apps/api/src/services/analytics/posthogCapture.js`) carries these property
/// keys, and both events reuse them so a sent → received → opened funnel joins
/// on `delivery_id` (== `nudge_id`) and `slot` with no mapping table:
///
///   nudge_id, delivery_id, send_row_id, variant, quote_id, local_hour,
///   slot, lang, decision_source, assigned_probability, event_scope
///
/// The task's required properties — `notification_id`, `category`, `slot` — are
/// always present. Keys the device cannot observe are `NSNull`, never invented,
/// so a missing key on a dashboard always means "app build older than this
/// tracker", never "the value was empty".
///
/// Only identifiers that arrive in the APNs payload are used: `delivery_id` /
/// `deliveryId` / `messageId`, `quoteId`, `scheduledTime` (the slot),
/// `deliveryDayLocal` (see `apps/api/src/jobs/problemNudgeApnsSenderJob.js`).
enum NotificationEngagementTracker {

    // MARK: - Events

    enum Engagement: String, CaseIterable {
        case received = "notification_received"
        case opened = "notification_opened"

        /// Same value space as `notification_sent`, different fact: the
        /// provider accepted the push vs. it reached / was opened on the device.
        var eventScope: String {
            switch self {
            case .received: return "CLIENT_NOTIFICATION_RECEIVED"
            case .opened: return "CLIENT_NOTIFICATION_OPENED"
            }
        }

        /// This app's existing Mixpanel event for the same fact.
        var mixpanelEvent: AnalyticsEvent {
            switch self {
            case .received: return .notificationReceived
            case .opened: return .notificationOpened
            }
        }
    }

    /// `notification_sent` is emitted by the manager backend (`manager`); these
    /// events are emitted by the app, so the source is stated, not reused.
    static let decisionSource = "client"

    private static let logger = Logger(subsystem: "com.anicca.ios", category: "NotificationEngagement")

    // MARK: - Entry points (called from AppDelegate's UNUserNotificationCenterDelegate)

    /// Foreground receipt: `userNotificationCenter(_:willPresent:)`.
    /// Fire-and-forget; never blocks the presentation options.
    @MainActor
    @discardableResult
    static func captureReceived(
        _ notification: UNNotification,
        distinctId: String,
        appVersion: String? = nil,
        appBuild: String? = nil,
        transport: PostHogCapturing = PostHogCaptureTransport.shared,
        mixpanel: @escaping @MainActor (AnalyticsEvent, [String: MixpanelType]) -> Void = NotificationEngagementTracker.reportToMixpanel
    ) -> Bool {
        let request = notification.request
        return record(
            event: .received,
            userInfo: request.content.userInfo,
            category: request.content.categoryIdentifier,
            requestIdentifier: request.identifier,
            appState: "foreground",
            appVersion: appVersion,
            appBuild: appBuild,
            distinctId: distinctId,
            transport: transport,
            mixpanel: mixpanel,
            body: request.content.body
        )
    }
    /// Open: `userNotificationCenter(_:didReceive:)`. Dismissals are skipped.
    @MainActor
    @discardableResult
    static func captureOpened(
        _ response: UNNotificationResponse,
        dismissAllActionIdentifier: String? = nil,
        distinctId: String,
        appVersion: String? = nil,
        appBuild: String? = nil,
        transport: PostHogCapturing = PostHogCaptureTransport.shared,
        mixpanel: @escaping @MainActor (AnalyticsEvent, [String: MixpanelType]) -> Void = NotificationEngagementTracker.reportToMixpanel
    ) -> Bool {
        let actionIdentifier = response.actionIdentifier
        guard shouldCaptureOpened(
            actionIdentifier: actionIdentifier,
            dismissAllActionIdentifier: dismissAllActionIdentifier
        ) else {
            logger.debug("notification_opened skipped (dismiss)")
            return false
        }
        let request = response.notification.request
        return record(
            event: .opened,
            userInfo: request.content.userInfo,
            category: request.content.categoryIdentifier,
            requestIdentifier: request.identifier,
            actionIdentifier: actionIdentifier,
            appVersion: appVersion,
            appBuild: appBuild,
            distinctId: distinctId,
            transport: transport,
            mixpanel: mixpanel,
            body: request.content.body
        )
    }

    /// A swipe-away (or this app's "dismiss all" action) is not an open.
    /// Everything else — default tap, action button — means the person engaged.
    static func shouldCaptureOpened(
        actionIdentifier: String,
        dismissAllActionIdentifier: String? = nil
    ) -> Bool {
        if actionIdentifier == UNNotificationDismissActionIdentifier { return false }
        if let dismissAllActionIdentifier, actionIdentifier == dismissAllActionIdentifier { return false }
        return true
    }

    // MARK: - Routing (unit-tested without a device)

    /// Builds the payload, then emits one event to PostHog and one to Mixpanel.
    /// Returns false when nothing was sent (dismissal or no person id).
    @MainActor
    @discardableResult
    static func record(
        event: Engagement,
        userInfo: [AnyHashable: Any],
        category: String,
        requestIdentifier: String = "",
        actionIdentifier: String? = nil,
        appState: String? = nil,
        lang: String? = nil,
        appVersion: String? = nil,
        appBuild: String? = nil,
        distinctId: String,
        transport: PostHogCapturing = PostHogCaptureTransport.shared,
        mixpanel: @escaping @MainActor (AnalyticsEvent, [String: MixpanelType]) -> Void = NotificationEngagementTracker.reportToMixpanel,
        body: String = ""
    ) -> Bool {
        let personId = distinctId.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !personId.isEmpty else {
            logger.debug("\(event.rawValue, privacy: .public) skipped (no distinct id)")
            return false
        }

        let props = properties(
            event: event,
            userInfo: userInfo,
            category: category,
            requestIdentifier: requestIdentifier,
            actionIdentifier: actionIdentifier,
            appState: appState,
            lang: lang,
            appVersion: appVersion,
            appBuild: appBuild,
            body: body
        )
        mixpanel(event.mixpanelEvent, mixpanelProperties(props))
        transport.capture(event: event.rawValue, distinctId: personId, properties: props)
        return true
    }

    /// The app's existing Mixpanel stream keeps receiving the same two events
    /// (T1201-2132 measured open rate from it). Mixpanel cannot store null, so
    /// only values it can carry are forwarded.
    @MainActor
    static func reportToMixpanel(_ event: AnalyticsEvent, _ properties: [String: MixpanelType]) {
        AnalyticsManager.shared.track(event, properties: properties)
    }

    static func mixpanelProperties(_ props: [String: Any]) -> [String: MixpanelType] {
        var out: [String: MixpanelType] = [:]
        for (key, value) in props {
            // `$`-prefixed keys are PostHog's reserved system properties.
            guard !key.hasPrefix("$") else { continue }
            // NSNull must be dropped (Mixpanel has no null), and the value has
            // to satisfy the MixpanelType existential.
            if value is NSNull { continue }
            guard let value = value as? MixpanelType else { continue }
            out[key] = value
        }
        return out
    }

    // MARK: - Pure payload builder (unit-tested without a device)

    static func properties(
        event: Engagement,
        userInfo: [AnyHashable: Any],
        category: String,
        requestIdentifier: String = "",
        actionIdentifier: String? = nil,
        appState: String? = nil,
        lang: String? = nil,
        appVersion: String? = nil,
        appBuild: String? = nil,
        body: String = ""
    ) -> [String: Any] {
        let deliveryId = nonEmpty(userInfo["delivery_id"])
            ?? nonEmpty(userInfo["deliveryId"])
            ?? nonEmpty(userInfo["messageId"])
        let slot = nonEmpty(userInfo["scheduledTime"]) ?? nonEmpty(userInfo["slot"])
        let quoteId = nonEmpty(userInfo["quoteId"])
        let variant = nonEmpty(userInfo["variant"])
        let deliveryDayLocal = nonEmpty(userInfo["deliveryDayLocal"])
        let templateId = NotificationTemplateIdentity.templateId(quoteId: quoteId, body: body)

        var props: [String: Any] = [
            // Required by T1207-0945: identity, category and slot on every event.
            "notification_id": orNull(deliveryId ?? nonEmpty(requestIdentifier)),
            "category": orNull(nonEmpty(category)),
            "slot": orNull(slot),
            // Identity: delivery_id == nudge_id on the sent side.
            "nudge_id": orNull(deliveryId),
            "delivery_id": orNull(deliveryId),
            // Per-device DB row id exists only server-side.
            "send_row_id": NSNull(),
            // Manager-selected variant / probability are not shipped in the payload.
            "variant": orNull(variant),
            "quote_id": orNull(quoteId),
            // T1212-0945: stable template identity for the per-person 7-day
            // repeat rate (quote id when the payload carries one, else body hash).
            // `quote_id` is null on every send today and `nudge_id` is per-send.
            "template_id": orNull(templateId),
            "local_hour": orNull(localHour(from: slot)),
            "lang": orNull(lang.flatMap { nonEmpty($0) }),
            "decision_source": decisionSource,
            // The manager only reveals this to the sender, never to the device.
            "assigned_probability": NSNull(),
            "event_scope": event.eventScope,
            // Not part of notification_sent, but the local day the slot belongs to.
            "delivery_day_local": orNull(deliveryDayLocal),
            // PostHog SDK conventions: attribute the event to this app build,
            // which the notification_sent side currently cannot (see
            // team/metrics/NOTIF-OPENED.md, data-gap note).
            "$lib": "anicca-ios-capture",
        ]
        if let appVersion = nonEmpty(appVersion) { props["$app_version"] = appVersion }
        if let appBuild = nonEmpty(appBuild) { props["$app_build"] = appBuild }
        if let actionIdentifier = nonEmpty(actionIdentifier) {
            props["action_identifier"] = actionIdentifier
        }
        if let appState = nonEmpty(appState) { props["app_state"] = appState }
        return props
    }

    /// "09:00" -> 9. Anything that is not a zero-padded HH:MM slot is null.
    static func localHour(from slot: String?) -> Int? {
        guard let slot, slot.count >= 2 else { return nil }
        let hourPart = slot.prefix(2)
        guard hourPart.count == 2,
              hourPart.allSatisfy({ $0.isNumber }),
              let hour = Int(hourPart),
              (0...23).contains(hour) else { return nil }
        return hour
    }

    static func nonEmpty(_ value: Any?) -> String? {
        guard let string = value as? String else { return nil }
        let trimmed = string.trimmingCharacters(in: .whitespacesAndNewlines)
        return trimmed.isEmpty ? nil : trimmed
    }

    static func orNull<T>(_ value: T?) -> Any {
        guard let value else { return NSNull() }
        return value
    }
}

// MARK: - PostHog transport

/// Anything that can deliver one capture. Tests inject a recorder so the
/// payload contract is exercised without the network.
protocol PostHogCapturing {
    func capture(event: String, distinctId: String, properties: [String: Any])
}

/// Minimal PostHog legacy capture transport (`POST /i/v0/e/`) — the same
/// contract the backend uses for `notification_sent`
/// (`apps/api/src/services/analytics/posthogCapture.js`). No SDK dependency, no
/// session replay, and fail-closed: without a project key nothing is sent and no
/// notification flow is ever blocked.
struct PostHogCaptureTransport: PostHogCapturing {
    static let defaultHost = URL(string: "https://us.i.posthog.com")!

    static let shared = PostHogCaptureTransport(
        apiKey: AppConfig.postHogAPICaptureKey,
        host: defaultHost,
        session: .shared
    )

    let apiKey: String?
    let host: URL
    let session: URLSession

    init(apiKey: String?, host: URL = PostHogCaptureTransport.defaultHost, session: URLSession = .shared) {
        self.apiKey = apiKey
        self.host = host
        self.session = session
    }

    func capture(event: String, distinctId: String, properties: [String: Any]) {
        guard let request = Self.makeRequest(
            apiKey: apiKey, host: host, event: event, distinctId: distinctId, properties: properties
        ) else { return }
        let session = self.session
        Task.detached(priority: .utility) {
            _ = try? await session.data(for: request)
        }
    }

    /// Pure request builder (unit-tested without a network).
    static func makeRequest(
        apiKey: String?,
        host: URL = PostHogCaptureTransport.defaultHost,
        event: String,
        distinctId: String,
        properties: [String: Any],
        timestamp: Date = Date()
    ) -> URLRequest? {
        guard let apiKey = apiKey?.trimmingCharacters(in: .whitespacesAndNewlines),
              !apiKey.isEmpty,
              !event.isEmpty,
              !distinctId.isEmpty else { return nil }

        let body: [String: Any] = [
            "api_key": apiKey,
            "event": event,
            "distinct_id": distinctId,
            "properties": properties,
            "timestamp": ISO8601DateFormatter().string(from: timestamp),
        ]
        guard let data = try? JSONSerialization.data(withJSONObject: body) else { return nil }

        var request = URLRequest(url: host.appendingPathComponent("i/v0/e/"))
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.timeoutInterval = 5
        request.httpBody = data
        return request
    }
}
