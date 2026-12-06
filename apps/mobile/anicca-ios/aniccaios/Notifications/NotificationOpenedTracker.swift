import Foundation
import OSLog
import UserNotifications
import Mixpanel

/// Captures the `notification_opened` analytics event when the user taps a
/// remote (APNs) affirmation notification.
///
/// Ported from anicca-products PR #1013 (merge `f0c54dae`). The original used
/// the PostHog SDK; this shipping app reports through `AnalyticsManager`
/// (Mixpanel), so the same event name and property keys are sent via
/// `AnalyticsManager.track(.notificationOpened, properties:)` instead.
///
/// Server contract: the backend `notification_sent` event carries these
/// property keys:
///
///   nudge_id, delivery_id, send_row_id, variant, quote_id, local_hour,
///   slot, lang, decision_source, assigned_probability, event_scope
///
/// The open event reuses the exact same keys so sent → opened can be joined on
/// `delivery_id` (and `slot`) with no mapping table. Keys the device cannot
/// observe are sent as `NSNull` instead of being dropped, so on a dashboard a
/// missing key always means "app build older than this tracker", never "the
/// value was empty".
///
/// Only identifiers that arrive in the APNs payload are used: `messageId` /
/// `deliveryId`, `quoteId`, `scheduledTime`, `deliveryDayLocal`. Nothing is
/// invented: a value that is not in the payload is reported as null.
enum NotificationOpenedTracker {
    static let eventName = "notification_opened"

    /// Same value space as `notification_sent`, different fact: the provider
    /// accepted the push vs. the person opened it on the device.
    static let eventScope = "CLIENT_NOTIFICATION_OPENED"

    /// `notification_sent` is emitted by the manager backend (`manager`); this
    /// event is emitted by the app, so the source is stated, not reused.
    static let decisionSource = "client"

    private static let logger = Logger(subsystem: "com.anicca.ios", category: "NotificationOpened")

    // MARK: - Capture

    /// Fire-and-forget capture for a notification interaction.
    /// Safe to call for every `didReceive` response; dismissals are skipped.
    @MainActor
    static func capture(_ response: UNNotificationResponse, lang: String? = nil) {
        let actionIdentifier = response.actionIdentifier
        guard shouldCapture(actionIdentifier: actionIdentifier) else {
            logger.debug("notification_opened skipped (dismiss)")
            return
        }

        let request = response.notification.request
        let props = properties(
            userInfo: request.content.userInfo,
            requestIdentifier: request.identifier,
            actionIdentifier: actionIdentifier,
            lang: lang ?? AppState.shared.effectiveLanguage.rawValue
        )
        AnalyticsManager.shared.track(.notificationOpened, properties: props)
    }

    /// A swipe-away is not an open. Everything else (default tap, action button)
    /// means the user engaged with the notification.
    static func shouldCapture(actionIdentifier: String) -> Bool {
        actionIdentifier != UNNotificationDismissActionIdentifier
    }

    // MARK: - Pure payload builder (unit-tested without a device)

    static func properties(
        userInfo: [AnyHashable: Any],
        requestIdentifier: String = "",
        actionIdentifier: String = UNNotificationDefaultActionIdentifier,
        lang: String? = nil
    ) -> [String: MixpanelType] {
        let deliveryId = nonEmpty(userInfo["delivery_id"])
            ?? nonEmpty(userInfo["deliveryId"])
            ?? nonEmpty(userInfo["messageId"])
        let slot = nonEmpty(userInfo["scheduledTime"])
        let quoteId = nonEmpty(userInfo["quoteId"])
        let variant = nonEmpty(userInfo["variant"])
        let deliveryDayLocal = nonEmpty(userInfo["deliveryDayLocal"])

        let props: [String: MixpanelType] = [
            // Identity: delivery_id == nudge_id on the sent side.
            "notification_id": orNull(deliveryId ?? nonEmpty(requestIdentifier)),
            "nudge_id": orNull(deliveryId),
            "delivery_id": orNull(deliveryId),
            // Per-device DB row id exists only server-side.
            "send_row_id": NSNull(),
            // Manager-selected variant / probability are not shipped in the payload.
            "variant": orNull(variant),
            "quote_id": orNull(quoteId),
            "local_hour": orNull(localHour(from: slot)),
            "slot": orNull(slot),
            "lang": orNull(lang.flatMap { nonEmpty($0) }),
            "decision_source": decisionSource,
            // The manager only reveals this to the sender, never to the device.
            "assigned_probability": NSNull(),
            "event_scope": eventScope,
            // Not part of notification_sent, but the local day the slot belongs to.
            "delivery_day_local": orNull(deliveryDayLocal),
            "action_identifier": actionIdentifier,
        ]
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

    private static func orNull<T>(_ value: T?) -> MixpanelType {
        guard let value else { return NSNull() }
        return (value as? MixpanelType) ?? NSNull()
    }
}
