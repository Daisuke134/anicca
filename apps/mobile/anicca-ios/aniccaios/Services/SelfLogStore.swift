import Foundation

/// Minimal in-app recording for the self-monitoring intervention
/// (one-tap logging). Emits event-outcome-v1 records, the same record
/// design as models/shared/event_outcome_v1.py and
/// models/shared/intervention_specs.py (#9843, #9856):
/// one delivery per assignment, control included, outcomes joined 1:1
/// by deliveryId, window overrun stays unobserved and is never
/// extended. Local JSONL only: no analytics, no network, no export.
struct SelfLogEvent: Codable, Equatable {
    struct Decision: Codable, Equatable {
        var deliveryId: String
        var interventionId: String?   // nil = control ("pass"); a meaningful value, not missing data
        var arm: String               // "control" | "treatment"
        var assignedProbability: Double
        var decidedAt: String
    }
    struct Outcome: Codable, Equatable {
        var outcomeName: String       // e.g. "self_log"; "app_open" is never success
        var proximalOutcome: Int?
        var outcomeWindowSec: Int
        var outcomeObserved: Bool
        var observedAt: String?
    }
    struct Provenance: Codable, Equatable {
        var source: String
        var releaseSha: String
    }
    var schemaVersion: String
    var recordKind: String            // "observation" | "simulation"
    var surface: String               // "app"
    var subjectId: String             // non-identifying local id
    var decision: Decision
    var outcome: Outcome?
    var provenance: Provenance
}

final class SelfLogStore {
    static let schemaVersion = "event-outcome-v1"
    static let targetOutcome = "self_log"
    static let outcomeWindowSec = 86400

    private let fileURL: URL
    private let encoder: JSONEncoder
    private let decoder: JSONDecoder

    init(fileURL: URL) {
        self.fileURL = fileURL
        self.encoder = JSONEncoder()
        self.decoder = JSONDecoder()
    }

    /// Record one assignment. Call for control too: without control
    /// deliveries there is no uplift, only correlations.
    @discardableResult
    func recordDelivery(deliveryId: String, subjectId: String, arm: String,
                        interventionId: String?, assignedProbability: Double,
                        decidedAt: String, releaseSha: String = "unknown") -> SelfLogEvent {
        let event = SelfLogEvent(
            schemaVersion: SelfLogStore.schemaVersion,
            recordKind: "observation",
            surface: "app",
            subjectId: subjectId,
            decision: .init(deliveryId: deliveryId,
                            interventionId: interventionId,
                            arm: arm,
                            assignedProbability: assignedProbability,
                            decidedAt: decidedAt),
            outcome: nil,
            provenance: .init(source: "app", releaseSha: releaseSha))
        append(event)
        return event
    }

    /// Attach the outcome to its delivery (1:1 join by deliveryId).
    /// observed=false means the window closed unobserved.
    func recordOutcome(deliveryId: String, observed: Bool, proximalOutcome: Int?,
                       observedAt: String?) {
        var events = readBack()
        guard let idx = events.firstIndex(where: { $0.decision.deliveryId == deliveryId }) else { return }
        events[idx].outcome = .init(outcomeName: SelfLogStore.targetOutcome,
                                    proximalOutcome: observed ? proximalOutcome : nil,
                                    outcomeWindowSec: SelfLogStore.outcomeWindowSec,
                                    outcomeObserved: observed,
                                    observedAt: observedAt)
        rewrite(events)
    }

    /// Read back every recorded event in write order.
    func readBack() -> [SelfLogEvent] {
        guard let data = try? Data(contentsOf: fileURL) else { return [] }
        return String(decoding: data, as: UTF8.self)
            .split(separator: "\n")
            .compactMap { try? decoder.decode(SelfLogEvent.self, from: Data($0.utf8)) }
    }

    private func append(_ event: SelfLogEvent) {
        guard let line = try? encoder.encode(event) else { return }
        if let handle = try? FileHandle(forWritingTo: fileURL) {
            handle.seekToEndOfFile()
            handle.write(line)
            handle.write(Data([0x0a]))
            try? handle.close()
        } else {
            try? (line + Data([0x0a])).write(to: fileURL)
        }
    }

    private func rewrite(_ events: [SelfLogEvent]) {
        let data = events.compactMap { try? encoder.encode($0) }
            .reduce(Data()) { $0 + $1 + Data([0x0a]) }
        try? data.write(to: fileURL)
    }
}
