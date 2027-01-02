import Combine
import Foundation

/// Optional Supabase Realtime (Phoenix WebSocket) & PostgREST client for Sit Together live presence
/// and cross-device Friend Streak check-ins (HARD RULE #1: connect existing Supabase Realtime, no custom server).
///
/// Reads `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` from Info.plist (injected by xcconfig, never hardcoded
/// in this public repository). When unconfigured or offline, degrades cleanly to `.localOnly` without errors.
enum SanghaBackendConfig {
    private static let urlKey = "SUPABASE_URL"
    private static let keyName = "SUPABASE_PUBLISHABLE_KEY"

    struct Credentials: Equatable {
        let baseURL: URL
        let publishableKey: String

        var realtimeWebSocketURL: URL? {
            guard var components = URLComponents(url: baseURL, resolvingAgainstBaseURL: false) else { return nil }
            components.scheme = baseURL.scheme == "http" ? "ws" : "wss"
            components.path = "/realtime/v1/websocket"
            components.queryItems = [
                URLQueryItem(name: "apikey", value: publishableKey),
                URLQueryItem(name: "vsn", value: "1.0.0"),
            ]
            return components.url
        }

        var checkinsRestURL: URL {
            baseURL.appendingPathComponent("rest/v1/sangha_checkins")
        }
    }

    static func current(bundle: Bundle = .main) -> Credentials? {
        guard let rawURL = bundle.infoDictionary?[urlKey] as? String,
              let rawKey = bundle.infoDictionary?[keyName] as? String else { return nil }
        let trimmedURL = rawURL.trimmingCharacters(in: .whitespacesAndNewlines)
        let trimmedKey = rawKey.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmedURL.isEmpty, !trimmedURL.hasPrefix("$("),
              !trimmedKey.isEmpty, !trimmedKey.hasPrefix("$("),
              let url = URL(string: trimmedURL),
              let host = url.host, !host.isEmpty else { return nil }
        return Credentials(baseURL: url, publishableKey: trimmedKey)
    }
}

@MainActor
final class SanghaRealtimeClient: ObservableObject {
    @Published private(set) var presence = SitTogetherPresence()

    private let topic = "realtime:sangha-sit-together"
    private let session: URLSession
    private let credentials: SanghaBackendConfig.Credentials?
    nonisolated(unsafe) private var socket: URLSessionWebSocketTask?
    nonisolated(unsafe) private var receiveTask: Task<Void, Never>?
    nonisolated(unsafe) private var heartbeatTask: Task<Void, Never>?
    private var refCounter = 0

    init(credentials: SanghaBackendConfig.Credentials? = SanghaBackendConfig.current(),
         session: URLSession? = nil) {
        self.credentials = credentials
        self.session = session ?? NetworkSessionManager.shared.session
    }

    func joinRoom(myCode: String) {
        guard socket == nil, let wsURL = credentials?.realtimeWebSocketURL else { return }
        let task = session.webSocketTask(with: wsURL)
        socket = task
        task.resume()

        let joinRef = nextRef()
        let joinPayload: [String: Any] = [
            "topic": topic,
            "event": "phx_join",
            "payload": [
                "config": [
                    "broadcast": ["self": false],
                    "presence": ["key": myCode],
                ]
            ],
            "ref": joinRef,
        ]
        sendJSON(joinPayload)

        let trackPayload: [String: Any] = [
            "topic": topic,
            "event": "presence",
            "payload": [
                "type": "presence",
                "event": "track",
                "payload": [
                    "code": myCode,
                    "joined_at": ISO8601DateFormatter().string(from: Date()),
                ],
            ],
            "ref": nextRef(),
        ]
        sendJSON(trackPayload)

        receiveTask = Task { [weak self] in
            await self?.listenLoop()
        }
        heartbeatTask = Task { [weak self] in
            await self?.heartbeatLoop()
        }
    }

    func sendRejoice(myCode: String) {
        guard socket != nil else { return }
        let payload: [String: Any] = [
            "topic": topic,
            "event": "broadcast",
            "payload": [
                "type": "broadcast",
                "event": "rejoice",
                "payload": ["code": myCode],
            ],
            "ref": nextRef(),
        ]
        sendJSON(payload)
    }

    func leaveRoom() {
        heartbeatTask?.cancel()
        heartbeatTask = nil
        receiveTask?.cancel()
        receiveTask = nil
        if let socket {
            let leavePayload: [String: Any] = [
                "topic": topic,
                "event": "phx_leave",
                "payload": [:],
                "ref": nextRef(),
            ]
            sendJSON(leavePayload)
            socket.cancel(with: .normalClosure, reason: nil)
        }
        socket = nil
        presence.reset()
    }

    /// Publishes today's civil-day practice completion to Supabase PostgREST when configured.
    func publishDailyCheckin(myCode: String, day: String) async {
        guard let credentials, SanghaCivilDay.isValid(day) else { return }
        var request = URLRequest(url: credentials.checkinsRestURL)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.setValue(credentials.publishableKey, forHTTPHeaderField: "apikey")
        request.setValue("Bearer \(credentials.publishableKey)", forHTTPHeaderField: "Authorization")
        request.setValue("resolution=merge-duplicates", forHTTPHeaderField: "Prefer")
        let body: [String: String] = ["member_code": myCode, "practice_day": day]
        request.httpBody = try? JSONSerialization.data(withJSONObject: body)
        _ = try? await session.data(for: request)
    }

    /// Fetches friends' check-in days for today from Supabase PostgREST when configured.
    func fetchFriendCheckins(codes: [String], day: String) async -> Set<String> {
        guard let credentials, !codes.isEmpty, SanghaCivilDay.isValid(day),
              var components = URLComponents(url: credentials.checkinsRestURL, resolvingAgainstBaseURL: false) else {
            return []
        }
        let joined = codes.joined(separator: ",")
        components.queryItems = [
            URLQueryItem(name: "select", value: "member_code"),
            URLQueryItem(name: "practice_day", value: "eq.\(day)"),
            URLQueryItem(name: "member_code", value: "in.(\(joined))"),
        ]
        guard let url = components.url else { return [] }
        var request = URLRequest(url: url)
        request.setValue(credentials.publishableKey, forHTTPHeaderField: "apikey")
        request.setValue("Bearer \(credentials.publishableKey)", forHTTPHeaderField: "Authorization")
        guard let (data, response) = try? await session.data(for: request),
              (response as? HTTPURLResponse)?.statusCode == 200,
              let rows = try? JSONSerialization.jsonObject(with: data) as? [[String: Any]] else {
            return []
        }
        return Set(rows.compactMap { $0["member_code"] as? String })
    }

    /// Exposed internally for unit tests to verify Phoenix message handling deterministically.
    func handleFrameText(_ text: String) {
        guard let data = text.data(using: .utf8),
              let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              let event = json["event"] as? String else { return }
        switch event {
        case "phx_reply":
            if let payload = json["payload"] as? [String: Any],
               (payload["status"] as? String) == "ok" {
                presence.markConnected()
            }
        case "presence_state":
            if let payload = json["payload"] as? [String: Any] {
                presence.applyPresenceState(payload)
            }
        case "presence_diff":
            if let payload = json["payload"] as? [String: Any] {
                presence.applyPresenceDiff(payload)
            }
        case "broadcast":
            if let payload = json["payload"] as? [String: Any],
               (payload["event"] as? String) == "rejoice" {
                presence.recordRejoiceBroadcast()
            }
        default:
            break
        }
    }

    private func listenLoop() async {
        while !Task.isCancelled, let activeSocket = socket {
            do {
                let message = try await activeSocket.receive()
                switch message {
                case .string(let text):
                    handleFrameText(text)
                case .data(let data):
                    if let text = String(data: data, encoding: .utf8) {
                        handleFrameText(text)
                    }
                @unknown default:
                    break
                }
            } catch {
                presence.reset()
                break
            }
        }
    }

    private func heartbeatLoop() async {
        while !Task.isCancelled, socket != nil {
            try? await Task.sleep(nanoseconds: 25_000_000_000)
            guard !Task.isCancelled, socket != nil else { break }
            sendJSON([
                "topic": "phoenix",
                "event": "heartbeat",
                "payload": [:],
                "ref": nextRef(),
            ])
        }
    }

    private func sendJSON(_ object: [String: Any]) {
        guard let socket,
              let data = try? JSONSerialization.data(withJSONObject: object),
              let text = String(data: data, encoding: .utf8) else { return }
        socket.send(.string(text)) { _ in }
    }

    private func nextRef() -> String {
        refCounter += 1
        return String(refCounter)
    }

    deinit {
        receiveTask?.cancel()
        heartbeatTask?.cancel()
        socket?.cancel(with: .normalClosure, reason: nil)
    }
}
