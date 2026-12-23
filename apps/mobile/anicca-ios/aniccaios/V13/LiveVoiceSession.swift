import AVFoundation
import Combine
import Foundation
import UIKit
#if DEBUG || ANICCA_INTERNAL_VOICE
@preconcurrency import WebRTC

/// Models are selected by the operator on the broker, never by or in the caller's app.
@MainActor
final class LiveVoiceSession: NSObject, ObservableObject, RTCDataChannelDelegate {
    enum Phase: Equatable { case idle, permission, connecting, connected, expired, stopPending, unavailable, microphoneDenied }
    @Published private(set) var phase: Phase = .idle

    private var peer: RTCPeerConnection?
    private var events: RTCDataChannel?
    private var sessionStarted = false
    private var activeSessionID: String?
    private var closingCalls: [ObjectIdentifier: (session: String, cleanup: Task<Void, Never>)] = [:]
    private(set) var microphoneStart: ContinuousClock.Instant?

    static func elapsedLabel(start: ContinuousClock.Instant, now: ContinuousClock.Instant) -> String {
        let seconds = max(0, start.duration(to: now).components.seconds)
        return String(format: "%02lld:%02lld", seconds / 60, seconds % 60)
    }

    private var micTrack: RTCAudioTrack?
    private static let factory: RTCPeerConnectionFactory = {
        RTCInitializeSSL()
        return RTCPeerConnectionFactory(encoderFactory: nil, decoderFactory: nil)
    }()
    private var run: Task<Void, Never>?
    private var audioInterruptions: AnyCancellable?
    private var audioStartObserver: LiveAudioStartObserver?
    private var generation = UUID()
    private var pendingStop: (@MainActor () -> Void)?
    private var deadline: ContinuousClock.Instant?

    func start(locale: String, grant: LiveVoiceMemberGrant, allowsAudio: @escaping @MainActor () -> Bool) {
        guard allowsAudio(), grant.isForCurrentMember, phase != .permission,
              phase != .connecting, phase != .connected else { return }
        stop()
        phase = .permission
        let id = generation
        run = Task { @MainActor [weak self] in
            guard let self else { return }
            guard await microphoneGranted() else {
                if generation == id { stop(); phase = .microphoneDenied }
                return
            }
            // The system permission sheet can invoke its callback just before the app is active again.
            let resumeBy = ContinuousClock.now + .seconds(2)
            while generation == id, UIApplication.shared.applicationState == .inactive,
                  ContinuousClock.now < resumeBy, !Task.isCancelled {
                do { try await Task.sleep(for: .milliseconds(50)) } catch { return }
            }
            guard generation == id, !Task.isCancelled else { return }
            guard allowsAudio(), UIApplication.shared.applicationState == .active,
                  let base = ManagerConfig.baseURL, base.scheme == "https",
                  grant.isForCurrentMember else {
                stop(); phase = .unavailable; return
            }
            phase = .connecting
            observeAudioInterruptions(id)
            // A deadline independent of delegate/completion callbacks also closes a hung connection.
            deadline = ContinuousClock.now + .seconds(25)
            let clockID = id
            Task { @MainActor [weak self] in
                try? await Task.sleep(for: .seconds(25))
                if self?.generation == clockID, self?.phase == .connecting { self?.fail(clockID) }
            }
            let client = ChatClient(baseURL: base)
            let owner = grant.owner
            do {
                try await connect(id: id, locale: locale, client: client, owner: owner, allowsAudio: allowsAudio)
            } catch {
                fail(id, error: error)
            }
        }
    }

    private func microphoneGranted() async -> Bool {
        await withCheckedContinuation { continuation in
            AVAudioSession.sharedInstance().requestRecordPermission { @Sendable granted in
                continuation.resume(returning: granted)
            }
        }
    }

    private func connect(id: UUID, locale: String, client: ChatClient, owner: ChatClient.Owner,
                         allowsAudio: @escaping @MainActor () -> Bool) async throws {
        let factory = Self.factory
        let config = RTCConfiguration()
        config.sdpSemantics = .unifiedPlan
        let constraints = RTCMediaConstraints(mandatoryConstraints: nil, optionalConstraints: nil)
        guard let transport = factory.peerConnection(with: config, constraints: constraints, delegate: nil) else { throw LiveError.unavailable }
        peer = transport

        // Media stays on WebRTC. Offer an audio track only, with no camera, file or STT.
        let audioSource = factory.audioSource(with: constraints)
        let track = factory.audioTrack(with: audioSource, trackId: "anicca-voice")
        track.isEnabled = false
        micTrack = track
        guard transport.add(track, streamIds: ["anicca-audio"]) != nil,
              let channel = transport.dataChannel(forLabel: "oai-events", configuration: RTCDataChannelConfiguration())
        else { throw LiveError.unavailable }
        events = channel
        channel.delegate = self

        let offer = try await makeOffer(transport, constraints: constraints)
        try check(id: id, owner: owner, allowsAudio: allowsAudio)
        try await setDescription(offer, on: transport, local: true)
        let gatherBy = ContinuousClock.now + .seconds(5)
        while transport.iceGatheringState != .complete, ContinuousClock.now < gatherBy {
            try check(id: id, owner: owner, allowsAudio: allowsAudio)
            try await Task.sleep(for: .milliseconds(50))
        }
        guard transport.iceGatheringState == .complete, let offerSDP = transport.localDescription?.sdp
        else { throw LiveError.unavailable }
        let (answer, callDeadline) = try await brokerAnswer(
            offerSDP, locale: locale, client: client, owner: owner, id: id, allowsAudio: allowsAudio
        )
        try check(id: id, owner: owner, allowsAudio: allowsAudio)
        try await setDescription(RTCSessionDescription(type: .answer, sdp: answer), on: transport, local: false)
        try check(id: id, owner: owner, allowsAudio: allowsAudio)
        let clock = ContinuousClock()
        // A delayed peer setup must not enable audio after the server lease has elapsed.
        guard clock.now < callDeadline else { teardown(phase: .expired); return }
        while clock.now < callDeadline {
            try check(id: id, owner: owner, allowsAudio: allowsAudio)
            switch transport.iceConnectionState {
            case .failed, .disconnected, .closed: throw LiveError.unavailable
            case .connected, .completed:
                if phase == .connecting, sessionStarted, channel.readyState == .open {
                    guard clock.now < callDeadline else { teardown(phase: .expired); return }
                    track.isEnabled = true
                    microphoneStart = clock.now
                    phase = .connected
                }
            default: break
            }
            try await clock.sleep(until: min(callDeadline, clock.now + .milliseconds(phase == .connecting ? 20 : 200)),
                                  tolerance: .zero)
        }
        if generation == id { teardown(phase: .expired) }
    }

    private func check(id: UUID, owner: ChatClient.Owner, allowsAudio: @MainActor () -> Bool) throws {
        guard !Task.isCancelled, id == generation, allowsAudio(), ChatClient.currentOwner() == owner,
              UIApplication.shared.applicationState == .active,
              phase != .connecting || (deadline.map { ContinuousClock.now < $0 } ?? false) else {
            throw LiveError.unavailable
        }
    }

    private func makeOffer(_ peer: RTCPeerConnection, constraints: RTCMediaConstraints) async throws -> RTCSessionDescription {
        try await withCheckedThrowingContinuation { continuation in
            peer.offer(for: constraints) { offer, _ in
                if let offer { continuation.resume(returning: offer) }
                else { continuation.resume(throwing: LiveError.unavailable) }
            }
        }
    }

    private func setDescription(_ sdp: RTCSessionDescription, on peer: RTCPeerConnection, local: Bool) async throws {
        try await withCheckedThrowingContinuation { (continuation: CheckedContinuation<Void, Error>) in
            let done: (Error?) -> Void = { error in
                if error == nil { continuation.resume() }
                else { continuation.resume(throwing: LiveError.unavailable) }
            }
            if local { peer.setLocalDescription(sdp, completionHandler: done) }
            else { peer.setRemoteDescription(sdp, completionHandler: done) }
        }
    }

    private enum LiveError: Error { case unavailable, stopPending }
    private func brokerAnswer(_ sdp: String, locale: String, client: ChatClient, owner: ChatClient.Owner,
                              id: UUID, allowsAudio: @MainActor () -> Bool) async throws -> (String, ContinuousClock.Instant) {
        guard let credential = await client.token(forLiveMember: owner),
              client.identity() == owner else { throw LiveError.unavailable }
        try check(id: id, owner: owner, allowsAudio: allowsAudio)
        var request = URLRequest(url: client.baseURL.appendingPathComponent("manager/voice/live/session"))
        request.httpMethod = "POST"
        request.timeoutInterval = 18
        request.cachePolicy = .reloadIgnoringLocalCacheData
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.setValue("Bearer " + credential, forHTTPHeaderField: "Authorization")
        request.httpBody = try JSONSerialization.data(withJSONObject: [
            "offer_sdp": sdp, "locale": locale, "consent_version": "live-audio-v1"
        ])
        let config = URLSessionConfiguration.ephemeral
        config.timeoutIntervalForResource = 18
        config.waitsForConnectivity = false
        let brokerSession = URLSession(configuration: config, delegate: VoiceBrokerNoRedirect(), delegateQueue: nil)
        defer { brokerSession.finishTasksAndInvalidate() }
        let requestStarted = ContinuousClock.now
        let (data, response) = try await brokerSession.data(for: request)
        if let http = response as? HTTPURLResponse, http.statusCode == 409,
           http.url == request.url, data.count <= 4096,
           let problem = try? JSONDecoder().decode([String: String].self, from: data),
           problem["code"] == "voice_stop_pending" {
            try check(id: id, owner: owner, allowsAudio: allowsAudio)
            throw LiveError.stopPending
        }
        guard let http = response as? HTTPURLResponse, http.statusCode == 201,
              http.url == request.url, data.count <= 96 * 1024,
              let sessionID = (try? JSONDecoder().decode(StopPayload.self, from: data))?.session_id,
              (1...256).contains(sessionID.utf8.count), sessionID.utf8.allSatisfy({ (33...126).contains($0) })
        else { throw LiveError.unavailable }
        // Retain the ID even if the lease or SDP is invalid. A late reply must
        // close its own call without replacing the next generation's callback.
        let notify: @MainActor () -> Void = {
            Task { @MainActor in
                await Self.notifyStop(client: client, owner: owner, sessionID: sessionID)
            }
        }
        if generation != id || Task.isCancelled {
            notify()
            throw LiveError.unavailable
        }
        activeSessionID = sessionID
        pendingStop = notify
        guard let result = try? JSONDecoder().decode(LiveVoiceLease.self, from: data),
              result.session_id == sessionID, result.answer_sdp.hasPrefix("v=0"),
              let callDeadline = result.deadline(requestStarted: requestStarted, now: ContinuousClock.now)
        else { throw LiveError.unavailable }
        return (result.answer_sdp, callDeadline)
    }

    private struct StopPayload: Codable { let session_id: String }

    // One bounded notification. Neither HTTP acceptance nor a timeout proves
    // provider closure. The broker watchdog remains responsible for readback.
    private static func notifyStop(client: ChatClient, owner: ChatClient.Owner, sessionID: String) async {
        guard client.baseURL.scheme == "https", case .member = owner, client.identity() == owner,
              let token = await client.token(forLiveMember: owner), client.identity() == owner,
              let body = try? JSONEncoder().encode(StopPayload(session_id: sessionID)) else { return }
        var request = URLRequest(url: client.baseURL.appendingPathComponent("manager/voice/live/stop"))
        request.httpMethod = "POST"
        request.timeoutInterval = 5
        request.httpBody = body
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.setValue("Bearer " + token, forHTTPHeaderField: "Authorization")
        let config = URLSessionConfiguration.ephemeral
        config.timeoutIntervalForResource = 5
        config.waitsForConnectivity = false
        let session = URLSession(configuration: config, delegate: VoiceBrokerNoRedirect(), delegateQueue: nil)
        defer { session.finishTasksAndInvalidate() }
        _ = try? await session.data(for: request)
    }

    func stop() { teardown(phase: .idle) }

    private func observeAudioInterruptions(_ id: UUID) {
        // The SDK holds delegates weakly. Bind each one to the call that installed it.
        let observer = LiveAudioStartObserver { [weak self] in self?.fail(id) }
        audioStartObserver = observer
        RTCAudioSession.sharedInstance().add(observer)
        let notifications = NotificationCenter.default
        audioInterruptions = notifications.publisher(for: AVAudioSession.interruptionNotification)
            .filter { @Sendable note in
                (note.userInfo?[AVAudioSessionInterruptionTypeKey] as? UInt) == AVAudioSession.InterruptionType.began.rawValue
            }
            .merge(with: notifications.publisher(for: AVAudioSession.mediaServicesWereLostNotification))
            .sink { @Sendable [weak self] _ in
                Task { @MainActor [weak self] in self?.fail(id) }
            }
    }

    private func fail(_ id: UUID, error: Error? = nil) {
        guard generation == id else { return }
        teardown(phase: (error as? LiveError) == .stopPending ? .stopPending : .unavailable)
    }

    private func teardown(phase next: Phase, remoteClosed: Bool = false) {
        generation = UUID()
        if let audioStartObserver {
            RTCAudioSession.sharedInstance().remove(audioStartObserver)
            self.audioStartObserver = nil
        }
        audioInterruptions = nil
        sessionStarted = false
        deadline = nil
        microphoneStart = nil
        run?.cancel(); run = nil
        if let track = micTrack { track.isEnabled = false }
        let transport = peer
        let channel = events
        // Mute both directions immediately. Keep the event channel for a short bounded graceful close.
        transport?.receivers.forEach { $0.track?.isEnabled = false }
        peer = nil; events = nil; micTrack = nil
        let session = activeSessionID
        activeSessionID = nil
        let notify = pendingStop
        pendingStop = nil
        notify?()
        phase = next
        guard let transport else { return }
        if !remoteClosed, let session, let channel, channel.readyState == .open {
            let closing = RTCDataBuffer(data: Data(#"{"type":"session.close"}"#.utf8), isBinary: false)
            let key = ObjectIdentifier(channel)
            // Keep this muted transport alive until its own terminal event or a bounded timeout.
            let cleanup = Task { @MainActor [self] in
                try? await Task.sleep(for: .seconds(15))
                closingCalls[key] = nil
                channel.delegate = nil
                channel.close()
                transport.close()
            }
            closingCalls[key] = (session, cleanup)
            if !channel.sendData(closing) { cleanup.cancel() }
        } else {
            channel?.delegate = nil
            channel?.close()
            transport.close()
        }
    }

    nonisolated func dataChannelDidChangeState(_ dataChannel: RTCDataChannel) {
        // ICE can stay connected after we lose the session control channel.
        let state = dataChannel.readyState
        guard state == .closing || state == .closed else { return }
        let identity = ObjectIdentifier(dataChannel)
        Task { @MainActor [weak self] in
            if let closing = self?.closingCalls[identity] {
                if state == .closed { closing.cleanup.cancel() }
                return
            }
            guard let self, self.events.map({ ObjectIdentifier($0) }) == identity else { return }
            self.fail(self.generation)
        }
    }

    nonisolated func dataChannel(_ dataChannel: RTCDataChannel, didReceiveMessageWith buffer: RTCDataBuffer) {
        guard !buffer.isBinary, buffer.data.count <= 512 * 1024,
              let payload = try? JSONSerialization.jsonObject(with: buffer.data) as? [String: Any],
              let event = payload["type"] as? String else { return }
        let sessionID = (payload["session"] as? [String: Any])?["id"] as? String
        // Discard transcripts and content. Interruption and turn-taking are provider-controlled.
        let identity = ObjectIdentifier(dataChannel)
        Task { @MainActor [weak self] in
            if let closing = self?.closingCalls[identity] {
                if event == "session.closed", sessionID == closing.session { closing.cleanup.cancel() }
                return
            }
            guard let self, self.events.map({ ObjectIdentifier($0) }) == identity else { return }
            if let sessionID, sessionID == self.activeSessionID {
                if event == "session.started", self.phase == .connecting { self.sessionStarted = true }
                if event == "session.closed" { self.teardown(phase: .idle, remoteClosed: true) }
            }
            if event == "error" { self.fail(self.generation) }
        }
    }
}

private final class LiveAudioStartObserver: NSObject, RTCAudioSessionDelegate {
    private nonisolated let onFailure: @MainActor @Sendable () -> Void

    init(onFailure: @escaping @MainActor @Sendable () -> Void) {
        self.onFailure = onFailure
    }

    nonisolated func audioSession(_ session: RTCAudioSession, failedToSetActive active: Bool, error: Error) {
        if active { DispatchQueue.main.async(execute: onFailure) }
    }

    nonisolated func audioSession(_ session: RTCAudioSession, audioUnitStartFailedWithError error: Error) {
        DispatchQueue.main.async(execute: onFailure)
    }
}

/// A server-granted, bounded local cutoff, not a substitute for provider closure.
struct LiveVoiceLease: Decodable {
    let answer_sdp: String
    let session_id: String
    let remaining_ms: Int
    let max_seconds: Int?

    func deadline(requestStarted: ContinuousClock.Instant, now: ContinuousClock.Instant) -> ContinuousClock.Instant? {
        let limit = max_seconds ?? 60
        guard (1...300).contains(limit), (1...(limit * 1000)).contains(remaining_ms) else { return nil }
        // Counting from before transport starts subtracts the entire exchange conservatively.
        let end = requestStarted + .milliseconds(remaining_ms)
        return now < end ? end : nil
    }
}

#endif

/// Private gateway response under the existing signed member identity. Local
/// flags or cached migration data cannot satisfy this decision.
struct LiveVoiceConsentDecision: Decodable {
    static let currentVersion = "live-audio-v1"
    let version: String
    let granted: Bool
    let revision: String?

    fileprivate(set) var callAvailable: Bool?

    enum CodingKeys: String, CodingKey {
        case version, granted, revision
        case callAvailable = "call_available"
    }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        version = try c.decode(String.self, forKey: .version)
        granted = try c.decode(Bool.self, forKey: .granted)
        callAvailable = try c.decodeIfPresent(Bool.self, forKey: .callAvailable)
        guard c.contains(.revision) else {
            throw DecodingError.keyNotFound(CodingKeys.revision,
                .init(codingPath: decoder.codingPath, debugDescription: "Missing Live consent revision"))
        }
        revision = try c.decodeIfPresent(String.self, forKey: .revision)
    }

    var isValid: Bool {
        guard version == Self.currentVersion else { return false }
        guard let revision else { return !granted }
        return revision.utf8.count == 32 && revision.utf8.allSatisfy { (48...57).contains($0) || (97...102).contains($0) }
    }
}

struct LiveVoiceMemberGrant {
    let owner: ChatClient.Owner
    let decision: LiveVoiceConsentDecision

    @MainActor var isForCurrentMember: Bool {
        guard case .member = owner else { return false }
        return decision.isValid && decision.granted && decision.callAvailable != false && ChatClient.currentOwner() == owner
    }
}

@MainActor
struct LiveVoiceConsentClient {
    let client: ChatClient
    let owner: ChatClient.Owner
    enum ConsentError: Error { case unavailable, credential, connection, service }

    func read() async throws -> LiveVoiceConsentDecision { try await send(nil) }

    /// Only a direct UI action calls this. Read again immediately before CAS;
    /// never replay an ambiguous or conflicting PUT.
    func setByUser(_ granted: Bool) async throws -> LiveVoiceConsentDecision {
        #if !DEBUG && !ANICCA_INTERNAL_VOICE
        guard !granted else { throw ConsentError.unavailable }
        #endif
        let previous = try await read()
        if !granted && !previous.granted { return previous }
        // A pause blocks new grants, never withdrawal. Return the GET so the UI
        // can still offer withdrawal when another client already granted consent.
        if granted && previous.callAvailable == false { return previous }
        var current = try await send((granted, previous.revision))
        if current.callAvailable == nil { current.callAvailable = previous.callAvailable }
        guard current.granted == granted, let revision = current.revision, revision != previous.revision
        else { throw ConsentError.unavailable }
        return current
    }

    private func send(_ change: (Bool, String?)?) async throws -> LiveVoiceConsentDecision {
        guard client.baseURL.scheme == "https", case .member = owner, client.identity() == owner,
              !Task.isCancelled, let token = await client.token(forLiveMember: owner),
              client.identity() == owner, !Task.isCancelled
        else { throw ConsentError.credential }
        let url = client.baseURL.appendingPathComponent("manager/voice/live/consent")
        var request = URLRequest(url: url)
        request.httpMethod = change == nil ? "GET" : "PUT"
        request.cachePolicy = .reloadIgnoringLocalCacheData
        request.timeoutInterval = 12
        request.setValue("Bearer " + token, forHTTPHeaderField: "Authorization")
        if let (granted, revision) = change {
            request.setValue("application/json", forHTTPHeaderField: "Content-Type")
            let payload: [String: Any] = ["version": LiveVoiceConsentDecision.currentVersion,
                                         "granted": granted, "expected_revision": revision.map { $0 as Any } ?? NSNull()]
            request.httpBody = try JSONSerialization.data(withJSONObject: payload)
        }
        let config = URLSessionConfiguration.ephemeral
        config.timeoutIntervalForResource = 15
        config.waitsForConnectivity = false
        let session = URLSession(configuration: config, delegate: VoiceBrokerNoRedirect(), delegateQueue: nil)
        defer { session.finishTasksAndInvalidate() }
        func fetch(_ request: URLRequest) async throws -> (Data, URLResponse) {
            do { return try await session.data(for: request) }
            catch { throw ConsentError.connection }
        }
        var (bytes, response) = try await fetch(request)
        // Clock skew can leave a locally valid credential expired at the relay.
        // Retry only the read, never a consent mutation or session creation.
        if change == nil, let rejection = response as? HTTPURLResponse,
           rejection.statusCode == 401, rejection.url == url {
            guard !Task.isCancelled, client.identity() == owner,
                  let renewed = await client.token(forLiveMember: owner, refresh: true),
                  renewed != token, !Task.isCancelled, client.identity() == owner
            else { throw ConsentError.credential }
            request.setValue("Bearer " + renewed, forHTTPHeaderField: "Authorization")
            (bytes, response) = try await fetch(request)
        }
        guard !Task.isCancelled, client.identity() == owner, let http = response as? HTTPURLResponse,
              http.url == url else { throw ConsentError.unavailable }
        if http.statusCode == 404 || (500...599).contains(http.statusCode) { throw ConsentError.service }
        guard http.statusCode == 200, bytes.count <= 4096,
              let decision = try? JSONDecoder().decode(LiveVoiceConsentDecision.self, from: bytes), decision.isValid
        else { throw ConsentError.unavailable }
        return decision
    }
}

/// SDP can contain host candidates; never forward it or the broker credential to a redirected origin.
private final class VoiceBrokerNoRedirect: NSObject, URLSessionTaskDelegate, @unchecked Sendable {
    nonisolated func urlSession(_ session: URLSession, task: URLSessionTask,
                                willPerformHTTPRedirection response: HTTPURLResponse,
                                newRequest request: URLRequest,
                                completionHandler: @escaping @Sendable (URLRequest?) -> Void) {
        completionHandler(nil)
    }
}
