import AVFoundation
import Combine
import Foundation
import UIKit
@preconcurrency import WebRTC

/// Models are selected by the operator on the broker, never by or in the caller's app.
@MainActor
final class LiveVoiceSession: NSObject, ObservableObject, RTCDataChannelDelegate {
    enum Phase: Equatable { case idle, permission, connecting, connected, unavailable, microphoneDenied }
    @Published private(set) var phase: Phase = .idle

    private var peer: RTCPeerConnection?
    private var events: RTCDataChannel?
    private var micTrack: RTCAudioTrack?
    private static let factory: RTCPeerConnectionFactory = {
        RTCInitializeSSL()
        return RTCPeerConnectionFactory(encoderFactory: nil, decoderFactory: nil)
    }()
    private var run: Task<Void, Never>?
    private var generation = UUID()
    private var deadline: ContinuousClock.Instant?

    func start(locale: String, allowsAudio: @escaping @MainActor () -> Bool) {
        guard allowsAudio(), phase != .permission, phase != .connecting, phase != .connected else { return }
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
                  let owner = ChatClient.currentOwner() else {
                stop(); phase = .unavailable; return
            }
            phase = .connecting
            // A deadline independent of delegate/completion callbacks also closes a hung connection.
            deadline = ContinuousClock.now + .seconds(25)
            let clockID = id
            Task { @MainActor [weak self] in
                try? await Task.sleep(for: .seconds(25))
                if self?.generation == clockID, self?.phase == .connecting { self?.fail(clockID) }
            }
            let client = ChatClient(baseURL: base)
            do {
                try await connect(id: id, locale: locale, client: client, owner: owner, allowsAudio: allowsAudio)
            } catch {
                fail(id)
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
        let answer = try await brokerAnswer(offerSDP, locale: locale, client: client, owner: owner,
                                            id: id, allowsAudio: allowsAudio)
        try check(id: id, owner: owner, allowsAudio: allowsAudio)
        try await setDescription(RTCSessionDescription(type: .answer, sdp: answer), on: transport, local: false)
        try check(id: id, owner: owner, allowsAudio: allowsAudio)
        // Initial audio is enabled only after the authorized broker sets up its vetted peer.
        track.isEnabled = true
        // The broker must impose the authoritative duration cap. This is a local backstop.
        let maxLocalEnd = ContinuousClock.now + .seconds(60)
        while ContinuousClock.now < maxLocalEnd {
            try check(id: id, owner: owner, allowsAudio: allowsAudio)
            switch transport.iceConnectionState {
            case .failed, .disconnected, .closed: throw LiveError.unavailable
            default: break
            }
            try await Task.sleep(for: .milliseconds(200))
        }
        if generation == id { stop() }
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

    private enum LiveError: Error { case unavailable }
    private struct BrokerReply: Decodable {
        let answer_sdp: String
        let session_id: String
    }

    private func brokerAnswer(_ sdp: String, locale: String, client: ChatClient, owner: ChatClient.Owner,
                              id: UUID, allowsAudio: @MainActor () -> Bool) async throws -> String {
        guard let credential = await client.token(refresh: false),
              client.identity() == owner else { throw LiveError.unavailable }
        try check(id: id, owner: owner, allowsAudio: allowsAudio)
        var request = URLRequest(url: client.baseURL.appendingPathComponent("manager/voice/live/session"))
        request.httpMethod = "POST"
        request.timeoutInterval = 12
        request.cachePolicy = .reloadIgnoringLocalCacheData
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.setValue("Bearer " + credential, forHTTPHeaderField: "Authorization")
        request.httpBody = try JSONSerialization.data(withJSONObject: [
            "offer_sdp": sdp, "locale": locale, "consent_version": "live-audio-v1"
        ])
        let config = URLSessionConfiguration.ephemeral
        config.timeoutIntervalForResource = 15
        config.waitsForConnectivity = false
        let brokerSession = URLSession(configuration: config, delegate: VoiceBrokerNoRedirect(), delegateQueue: nil)
        defer { brokerSession.finishTasksAndInvalidate() }
        let (data, response) = try await brokerSession.data(for: request)
        guard let http = response as? HTTPURLResponse, http.statusCode == 201,
              http.url == request.url, data.count <= 96 * 1024,
              let result = try? JSONDecoder().decode(BrokerReply.self, from: data),
              !result.session_id.isEmpty, result.answer_sdp.hasPrefix("v=0")
        else { throw LiveError.unavailable }
        return result.answer_sdp
    }

    func stop() { teardown(phase: .idle) }

    private func fail(_ id: UUID) {
        guard generation == id else { return }
        teardown(phase: .unavailable)
    }

    private func teardown(phase next: Phase) {
        generation = UUID()
        deadline = nil
        run?.cancel(); run = nil
        if let track = micTrack { track.isEnabled = false }
        let transport = peer
        let channel = events
        // Mute both directions immediately. Keep the event channel for a short bounded graceful close.
        transport?.receivers.forEach { $0.track?.isEnabled = false }
        peer = nil; events = nil; micTrack = nil
        phase = next
        guard let transport else { return }
        if let channel, channel.readyState == .open {
            let closing = RTCDataBuffer(data: Data(#"{"type":"session.close"}"#.utf8), isBinary: false)
            _ = channel.sendData(closing)
            Task { @MainActor in
                try? await Task.sleep(for: .seconds(1))
                channel.delegate = nil
                channel.close()
                transport.close()
            }
        } else {
            channel?.delegate = nil
            channel?.close()
            transport.close()
        }
    }

    nonisolated func dataChannelDidChangeState(_ dataChannel: RTCDataChannel) {}

    nonisolated func dataChannel(_ dataChannel: RTCDataChannel, didReceiveMessageWith buffer: RTCDataBuffer) {
        guard !buffer.isBinary, buffer.data.count <= 512 * 1024,
              let payload = try? JSONSerialization.jsonObject(with: buffer.data) as? [String: Any],
              let event = payload["type"] as? String else { return }
        // Discard transcripts and content. Interruption and turn-taking are provider-controlled.
        let identity = ObjectIdentifier(dataChannel)
        Task { @MainActor [weak self] in
            guard let self, self.events.map({ ObjectIdentifier($0) }) == identity else { return }
            if event == "session.started", self.phase == .connecting { self.phase = .connected }
            if event == "session.closed" { self.stop() }
            if event == "error" { self.fail(self.generation) }
        }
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
