import Foundation
import CryptoKit
import OSLog

/// Posts an on-device outcome to the authenticated Manager product service so the
/// sender's committed assignment and this observation join on the SAME
/// `delivery_id` in the private journal (Stage D of the pipeline contract).
///
/// Local `DecisionPointStore` remains the source of truth for the device. This
/// call is a best-effort mirror: a 409 ("sender assignment pending"), a network
/// failure, or a signed-out session must never fail the UI or invent an outcome.
/// The server records `in_window` from its own decision point, so no local
/// window is assumed here.
@MainActor
final class ManagerObservationService {
    static let shared = ManagerObservationService()

    /// Injectable transport so the observation POST can be tested without a live
    /// proxy. The production transport adds auth headers (which may refresh the
    /// token) and uses the shared session.
    typealias Transport = (_ request: URLRequest) async throws -> (Data, URLResponse)

    /// The exact wire body. Built and encoded before any auth work so it can be
    /// asserted in a unit test.
    struct Payload: Encodable, Equatable {
        let deliveryID: String
        let event: String
        let observedAt: Double
        enum CodingKeys: String, CodingKey { case deliveryID = "delivery_id", event, observedAt = "observed_at" }
    }

    struct Response: Decodable, Equatable {
        let deliveryID: String
        let accepted: Bool
        enum CodingKeys: String, CodingKey { case deliveryID = "delivery_id", accepted }
    }

    private let logger: Logger
    private let transport: Transport

    init() {
        self.logger = Logger(subsystem: "com.anicca.ios", category: "ManagerObservationService")
        self.transport = { request in
            var signed = request
            try await NetworkSessionManager.shared.setAuthHeaders(for: &signed)
            return try await NetworkSessionManager.shared.session.data(for: signed)
        }
    }

    init(transport: Transport) {
        self.logger = Logger(subsystem: "com.anicca.ios", category: "ManagerObservationService")
        self.transport = transport
    }

    var observationURL: URL { AppConfig.proxyBaseURL.appendingPathComponent("manager/observations") }
    var decisionRecordURL: URL { AppConfig.proxyBaseURL.appendingPathComponent("manager/decision-records") }

    struct DecisionRecord: Encodable, Equatable {
        let recordID: String
        let record: AssignmentRecord
        enum CodingKeys: String, CodingKey { case recordID = "record_id", record }
    }

    /// The assignment half of the journal row the server already validates in
    /// `models/manager/product/decision_records.py` (delivery_id, backend,
    /// fallback, stimulus.assigned_probability/message_id/policy_version).
    struct AssignmentRecord: Encodable, Equatable {
        let deliveryID: String
        let backend: String
        let fallback: Bool
        let decisionPointAt: String
        let candidateIDs: [String]
        let stimulus: Stimulus
        enum CodingKeys: String, CodingKey {
            case deliveryID = "delivery_id", backend, fallback
            case decisionPointAt = "decision_point_at", candidateIDs = "candidate_ids", stimulus
        }
        struct Stimulus: Encodable, Equatable {
            let messageID: String
            let assignedProbability: Double
            let policyVersion: String
            let candidateIDs: [String]
            enum CodingKeys: String, CodingKey {
                case messageID = "message_id", assignedProbability = "assigned_probability"
                case policyVersion = "policy_version", candidateIDs = "candidate_ids"
            }
        }
    }

    /// Returns true only when the server accepted (or already held) this exact
    /// observation. Duplicate posts are idempotent server-side.
    func post(deliveryId: String, event: ManagerBenchEvent, at date: Date = Date()) async -> Bool {
        await post(body: Payload(deliveryID: deliveryId, event: event.rawValue, observedAt: date.timeIntervalSince1970))
    }

    func post(body: Payload) async -> Bool {
        guard AppState.shared.authStatus.userId != nil else { return false }
        var request = URLRequest(url: observationURL)
        request.httpMethod = "POST"
        request.timeoutInterval = 15
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        do {
            request.httpBody = try JSONEncoder().encode(body)
            let (data, response) = try await transport(request)
            guard let http = response as? HTTPURLResponse, http.statusCode == 200 else {
                // 409 = sender assignment not yet committed; 401/503 = retry later.
                return false
            }
            return try JSONDecoder().decode(Response.self, from: data).deliveryID == body.deliveryID
        } catch {
            logger.debug("Manager observation not posted (delivery \(body.deliveryID, privacy: .public))")
            return false
        }
    }

    /// Post the sender's assignment (`decision_point`) to the durable journal so
    /// the consented export can see the assigned arm, its candidates and its
    /// probability beside the later outcome. `record_id` is deterministic per
    /// delivery so a replay is an accepted duplicate, never a second row.
    func postAssignment(deliveryPoint: [String: Any]?, deliveryId: String, at date: Date = Date()) async -> Bool {
        guard let deliveryPoint,
              let stimulus = deliveryPoint["stimulus"] as? [String: Any],
              let messageId = stimulus["message_id"] as? String,
              let policyVersion = stimulus["policy_version"] as? String,
              let probability = (stimulus["assigned_probability"] as? NSNumber)?.doubleValue,
              probability > 0, probability <= 1 else { return false }
        let record = AssignmentRecord(
            deliveryID: deliveryId,
            backend: (deliveryPoint["backend"] as? String) ?? "manager-v1",
            fallback: ((deliveryPoint["backend"] as? String) ?? "manager-v1") != "manager-v1",
            decisionPointAt: ISO8601DateFormatter().string(from: date),
            candidateIDs: (stimulus["candidate_ids"] as? [String]) ?? [messageId],
            stimulus: .init(messageID: messageId, assignedProbability: probability,
                            policyVersion: policyVersion, candidateIDs: (stimulus["candidate_ids"] as? [String]) ?? [messageId])
        )
        return await postDecisionRecord(DecisionRecord(recordID: Self.recordID(deliveryId), record: record))
    }

    /// Deterministic 64-hex id: the journal keys replay on (owner, record_id).
    static func recordID(_ deliveryId: String) -> String {
        SHA256.hash(data: Data(deliveryId.utf8)).map { String(format: "%02x", $0) }.joined()
    }

    func postDecisionRecord(_ body: DecisionRecord) async -> Bool {
        guard AppState.shared.authStatus.userId != nil else { return false }
        var request = URLRequest(url: decisionRecordURL)
        request.httpMethod = "POST"
        request.timeoutInterval = 15
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        do {
            request.httpBody = try JSONEncoder().encode(body)
            let (data, response) = try await transport(request)
            guard let http = response as? HTTPURLResponse, http.statusCode == 200 else { return false }
            return try JSONDecoder().decode(DecisionRecordAck.self, from: data).accepted
        } catch {
            logger.debug("Manager assignment not posted (delivery \(body.record.deliveryID, privacy: .public))")
            return false
        }
    }

    struct DecisionRecordAck: Decodable {
        let accepted: Bool
    }
}
