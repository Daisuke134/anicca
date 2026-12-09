import CoreLocation
import Foundation

/// 現在地と向きの継続レポーター (オーナー指示 12/9 23:51, anicca-ops #1412)。
/// 数秒おきに中継 (POST /manager/location) へ現在地・精度・向き・速度を送る。
/// エージェント側は GET /manager/location-latest で最新を読み、相対方向の道案内に使う。
///
/// iOS の許す範囲 (Apple 公式):
/// - バックグラウンド継続には「常に許可」+ UIBackgroundModes: location +
///   allowsBackgroundLocationUpdates = true が必要。
///   https://developer.apple.com/documentation/corelocation/handling-location-updates-in-the-background
/// - 画面ロック中も継続する。アプリを明示的に終了 (スワイプアップ) すると止まる。
/// - 電力を大きく使うため、歩行案内の用途に絞って distanceFilter 5m / 5秒間隔で送信する。
final class LocationReporter: NSObject, CLLocationManagerDelegate {
    static let shared = LocationReporter()

    private let manager = CLLocationManager()
    private var lastPostAt: Date = .distantPast
    private var lastPostedLocation: CLLocation?
    private var latestHeading: CLHeading?
    private let minPostInterval: TimeInterval = 5
    private let minPostDistance: CLLocationDistance = 5

    private override init() {
        super.init()
        manager.delegate = self
        manager.desiredAccuracy = kCLLocationAccuracyBest
        manager.distanceFilter = 5
        manager.headingFilter = 5
        manager.activityType = .otherNavigation
        manager.pausesLocationUpdatesAutomatically = false
        if #available(iOS 14.0, *) { manager.showsBackgroundLocationIndicator = true }
        manager.allowsBackgroundLocationUpdates = true
    }

    /// アプリ起動時に呼ぶ。権限が未決定なら「常に許可」を求める。許可済みなら即開始。
    func start() {
        switch manager.authorizationStatus {
        case .notDetermined:
            manager.requestAlwaysAuthorization()
        case .authorizedAlways, .authorizedWhenInUse:
            beginUpdates()
        case .denied, .restricted:
            break   // 本人が設定で許可するまで送らない (無断取得はしない)
        @unknown default:
            break
        }
    }

    private func beginUpdates() {
        manager.startUpdatingLocation()
        if CLLocationManager.headingAvailable() { manager.startUpdatingHeading() }
    }

    func locationManagerDidChangeAuthorization(_ manager: CLLocationManager) {
        switch manager.authorizationStatus {
        case .authorizedAlways, .authorizedWhenInUse: beginUpdates()
        default: break
        }
    }

    func locationManager(_ manager: CLLocationManager, didUpdateHeading newHeading: CLHeading) {
        latestHeading = newHeading
    }

    func locationManager(_ manager: CLLocationManager, didUpdateLocations locations: [CLLocation]) {
        guard let loc = locations.last, loc.horizontalAccuracy >= 0, loc.horizontalAccuracy <= 100 else { return }
        let now = Date()
        let movedEnough = lastPostedLocation.map { loc.distance(from: $0) >= minPostDistance } ?? true
        guard now.timeIntervalSince(lastPostAt) >= minPostInterval, movedEnough else { return }
        lastPostAt = now
        lastPostedLocation = loc
        Task { await post(loc) }
    }

    func locationManager(_ manager: CLLocationManager, didFailWithError error: Error) {
        // 一時的な取得失敗は次の更新に任せる (送信を止めない)
    }

    private func post(_ loc: CLLocation) async {
        guard let base = ManagerConfig.baseURL else { return }
        let client = ChatClient(baseURL: base)
        guard let token = await client.token(refresh: false) else { return }
        var payload: [String: Any] = [
            "lat": loc.coordinate.latitude,
            "lon": loc.coordinate.longitude,
            "accuracy": loc.horizontalAccuracy,
            "observed_at": ISO8601DateFormatter().string(from: loc.timestamp),
        ]
        if loc.speed >= 0 { payload["speed"] = loc.speed }
        if loc.course >= 0 { payload["heading"] = loc.course }
        else if let h = latestHeading, h.trueHeading >= 0 { payload["heading"] = h.trueHeading }
        var req = URLRequest(url: base.appendingPathComponent("manager/location"))
        req.httpMethod = "POST"
        req.timeoutInterval = 20
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        req.setValue("Bearer " + token, forHTTPHeaderField: "Authorization")
        req.httpBody = try? JSONSerialization.data(withJSONObject: payload)
        _ = try? await URLSession.shared.data(for: req)
    }
}
