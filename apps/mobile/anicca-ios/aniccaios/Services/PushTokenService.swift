import Foundation
import UIKit
import OSLog

/// この端末を、サーバーの知らせから抜けさせる。
///
/// 長老の知らせは、この端末が本人の記録から作る（ReminderPlanner）。サーバーの古い「ひとこと」は記録を知らず、
/// 英語のまま同じ時刻に重なるので受け取らない（成田さん 2027-01-01「本人向けでもない」）。
/// 番号を一度だけ届け、受け取られたら（2xx）登録を外し、次の起動からは登録しない。
/// 返事の中身では決めない。本番は profileId を返さないので、それを待つと、ずっと外れない。
/// 登録を外すのは遠隔の知らせだけ。端末の鐘の予約（anicca-d…、anicca-before-…）には、ここでは触れない。
@MainActor
final class PushTokenService {
    static let shared = PushTokenService()

    private let logger = Logger(subsystem: "com.anicca.ios", category: "PushTokenService")
    private let defaults = UserDefaults.standard
    private let onceKey = "com.anicca.apnsRegisteredOnce"

    private init() {}

    /// 番号を一度受け取ったか。受け取ったあとは、もう登録しない。
    var hasRegisteredOnce: Bool { defaults.bool(forKey: onceKey) }

    /// 登録のただ一つの入口。起動、許可、設定のどこから来ても、済んだ端末は外すだけ。
    func settle() {
        if hasRegisteredOnce {
            UIApplication.shared.unregisterForRemoteNotifications()
        } else {
            UIApplication.shared.registerForRemoteNotifications()
        }
    }

    private func leaveServerPushes() {
        defaults.set(true, forKey: onceKey)
        UIApplication.shared.unregisterForRemoteNotifications()
    }

    /// Stamps authenticated foreground activity so the backend stops sending
    /// affirmation nudges to a profile that has not opened the app in 7 days
    /// (ported from anicca-products #1004). No-op for a signed-out user.
    func recordAppOpen() async {
        var request = URLRequest(url: AppConfig.pushAppOpenURL)
        request.httpMethod = "POST"
        let network = NetworkSessionManager.shared
        do {
            try await network.setAuthHeaders(for: &request)
            guard request.value(forHTTPHeaderField: "Authorization") != nil else { return }
            let (_, response) = try await network.session.data(for: request)
            if (response as? HTTPURLResponse)?.statusCode != 204 {
                logger.debug("Foreground activity was not recorded")
            }
        } catch {
            logger.debug("Foreground activity request unavailable")
        }
    }

    func register(deviceToken: Data) async {
        let hex = deviceToken.map { String(format: "%02x", $0) }.joined()
        guard hex.count == 64 else {
            logger.error("Invalid device token length: \(hex.count, privacy: .public)")
            AnalyticsManager.shared.track(.notificationRegistrationResult, properties: [
                "result": "invalid_device_token",
                "source": "apns",
            ])
            return
        }

        var request = URLRequest(url: AppConfig.pushTokenRegisterURL)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")

        // Bind to device (no user-id required; backend will resolve securely).
        request.setValue(AppState.shared.resolveDeviceId(), forHTTPHeaderField: "device-id")

        // Help backend pick correct timezone/lang SSOT.
        request.setValue(TimeZone.current.identifier, forHTTPHeaderField: "x-timezone")
        request.setValue(AppState.shared.effectiveLanguage.rawValue, forHTTPHeaderField: "x-lang")

        let body: [String: Any] = [
            "token": hex,
            "platform": "ios"
        ]
        request.httpBody = try? JSONSerialization.data(withJSONObject: body)

        do {
            let (data, response) = try await NetworkSessionManager.shared.session.data(for: request)
            guard let http = response as? HTTPURLResponse else {
                retryNextLaunch()
                AnalyticsManager.shared.track(.notificationRegistrationResult, properties: [
                    "result": "failed",
                    "source": "server",
                    "error_code": "non_http_response",
                ])
                return
            }
            if (200..<300).contains(http.statusCode) {
                leaveServerPushes()
                let json = (try? JSONSerialization.jsonObject(with: data)) as? [String: Any]
                // T1213-0945: learn the server profile UUID so PostHog opens join
                // `notification_sent` (the backend returns it from this endpoint).
                PostHogIdentity.recordServerProfileId(json?["profileId"] as? String)
                let isRemoteEnabled = (json?["remoteProblemNudgesEnabled"] as? Bool) == true
                AnalyticsManager.shared.track(.notificationRegistrationResult, properties: [
                    "result": json?["remoteProblemNudgesEnabled"] is Bool ? "registered" : "response_unrecognized",
                    "source": "server",
                    "server_status_code": http.statusCode,
                    "remote_enabled": isRemoteEnabled,
                    "plan_tier": AppState.shared.subscriptionInfo.isEntitled ? "pro" : "free",
                ])
                return
            }
            retryNextLaunch()
            AnalyticsManager.shared.track(.notificationRegistrationResult, properties: [
                "result": "failed",
                "source": "server",
                "server_status_code": http.statusCode,
            ])
            logger.error("Push token register failed http=\(http.statusCode, privacy: .public)")
        } catch {
            retryNextLaunch()
            AnalyticsManager.shared.track(.notificationRegistrationResult, properties: [
                "result": "failed",
                "source": "server",
                "error_code": String((error as NSError).code),
            ])
            logger.error("Push token register failed: \(error.localizedDescription, privacy: .public)")
        }
    }

    /// 届けられなかった。前の版で番号を知っているサーバーから古い知らせが来ないよう、いまは外し、次の起動でもう一度だけ試す。
    private func retryNextLaunch() {
        UIApplication.shared.unregisterForRemoteNotifications()
    }
}
