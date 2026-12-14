import Foundation
import OSLog
import RevenueCat

/// One PostHog identity for both push streams (T1213-0945-NOTIF-IDENTITY-JOIN).
///
/// The backend's `notification_sent` is captured server-side under the `profiles.id`
/// UUID it resolves from the `device-id` header (with `$process_person_profile:false`).
/// This app used to report RevenueCat's anonymous `appUserID` (`$RCAnonymousID:…`) as
/// the distinct_id of `notification_received` / `notification_opened`, so the two
/// streams never joined (measured per-person join 0/6 over 30 days, MG06).
///
/// The backend now returns that same profile UUID from `POST /mobile/push/token`
/// (`push.js`). This store keeps it and the app uses it as the notification
/// distinct_id, emitting one PostHog `$identify` to merge the previous anonymous id
/// into it so events from before and after the switch belong to one person.
///
/// Docs: https://posthog.com/docs/product-analytics/identify — `identify` merges the
/// anonymous person *into* the identified person.
@MainActor
enum PostHogIdentity {

    /// Server profile UUID (`profiles.id`) — the exact id `notification_sent` uses.
    static let serverProfileIdKey = "com.anicca.posthog.serverProfileId"
    /// The distinct_id last merged into `serverProfileId`, so `$identify` fires once.
    static let mergedFromKey = "com.anicca.posthog.mergedFromDistinctId"

    private static let logger = Logger(subsystem: "com.anicca.ios", category: "PostHogIdentity")
    private static let defaults = UserDefaults.standard

    /// Tests inject a recorder; production posts through the shared transport.
    static var transport: PostHogCapturing = PostHogCaptureTransport.shared

    /// The canonical server profile UUID, if the push registration already returned it.
    static var serverProfileId: String? {
        let value = defaults.string(forKey: serverProfileIdKey)?
            .trimmingCharacters(in: .whitespacesAndNewlines)
        return (value?.isEmpty ?? true) ? nil : value
    }

    /// RevenueCat's appUserID when configured, else the device id. This is the id the
    /// app reported before the server profile UUID was known.
    static var localDistinctId: String {
        let revenueCatId = SubscriptionManager.shared.isConfigured
            ? Purchases.shared.appUserID.trimmingCharacters(in: .whitespacesAndNewlines)
            : ""
        return revenueCatId.isEmpty ? AppState.shared.resolveDeviceId() : revenueCatId
    }

    /// Distinct id for the notification events: the server profile UUID when known
    /// (so opens join sends), otherwise the local id (fail-open, never dropped).
    static var distinctId: String { serverProfileId ?? localDistinctId }

    /// Persist the server profile UUID returned by push registration, and merge the
    /// previous distinct_id into it exactly once so historical `notification_opened`
    /// events join the same person as `notification_sent`.
    ///
    /// - Parameter previousDistinctId: the id to merge in; defaults to the current
    ///   local id. Tests pass an explicit value so they never depend on RevenueCat.
    static func recordServerProfileId(_ raw: String?, previousDistinctId: String? = nil) {
        guard let incoming = raw?.trimmingCharacters(in: .whitespacesAndNewlines), !incoming.isEmpty else {
            return
        }

        let storedBefore = serverProfileId
        defaults.set(incoming, forKey: serverProfileIdKey)

        // Nothing to merge when the app already reports this id, or this exact merge
        // was already emitted (avoid one `$identify` event per launch).
        let previous = previousDistinctId ?? localDistinctId
        guard previous != incoming,
              storedBefore != incoming,
              defaults.string(forKey: mergedFromKey) != previous else {
            return
        }

        emitIdentify(distinctId: incoming, previousDistinctId: previous)
        defaults.set(previous, forKey: mergedFromKey)
        logger.info("PostHog identity merged into the server profile id")
    }

    /// Emit PostHog's `$identify` merge through the same `/i/v0/e/` capture the
    /// notification events use. `$anon_distinct_id` is the id being merged in.
    static func emitIdentify(distinctId: String, previousDistinctId: String?) {
        var properties: [String: Any] = ["$lib": "anicca-ios-capture"]
        if let previousDistinctId, !previousDistinctId.isEmpty, previousDistinctId != distinctId {
            properties["$anon_distinct_id"] = previousDistinctId
        }
        transport.capture(event: "$identify", distinctId: distinctId, properties: properties)
    }
}
