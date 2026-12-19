import Foundation

enum DuetStyle: String, CaseIterable, Sendable {
    case auto, comic, encourage, listen
}

struct DuetInput: Equatable, Sendable {
    let text: String
    let style: DuetStyle
    let lang: String
    var liveHistory: String? = nil
    var context: [String: String] { ["lang":lang, "duet_style":style.rawValue] }

    // A legacy /chat server must reject the empty message before looking up personal data.
    func body() throws -> Data {
        var payload: [String: Any] = ["message": "", "duet_text": text, "context": context]
        if let liveHistory {
            payload["duet_scene"] = style == .comic ? "duo" : "conversation"
            if !liveHistory.isEmpty { payload["duet_history"] = liveHistory }
        }
        return try JSONSerialization.data(withJSONObject: payload)
    }
}

enum DuetAnswer: Equatable, Sendable {
    case line(DuetStyle, String)
    case silence
}

struct DuetPolicy: Sendable {
    private struct Response: Decodable {
        let duet: Bool
        let simulated: Bool
        let degraded: Bool?
        let choice: String
        let reply: String?
    }
    struct Request: Sendable {
        let id = UUID()
        let input: DuetInput
        let charge: Bool
        let privateCall: Bool
    }
    enum LivePhase: Sendable { case off, listening, waiting, speaking }
    private(set) var live = LivePhase.off
    private var exchanges: [String] = []

    /// Only a complete microphone turn is a command. Quotes and negations
    /// inside a longer line are conversation, including during a skit.
    static func endsLiveCall(_ transcript: String) -> Bool {
        let words = transcript.folding(options: [.widthInsensitive], locale: nil)
            .lowercased()
            .trimmingCharacters(in: .punctuationCharacters.union(.whitespacesAndNewlines))
            .split(whereSeparator: { $0.isWhitespace })
            .joined(separator: " ")
        switch words {
        case "end the call", "end call", "hang up", "stop live conversation",
             "terminar la llamada", "terminar conversación", "cuelga",
             "raccroche", "terminer la conversation", "terminer l’appel", "terminer l'appel",
             "anruf beenden", "gespräch beenden", "auflegen",
             "encerrar a chamada", "encerrar conversa", "desligar a chamada":
            return true
        default:
            switch words.replacingOccurrences(of: " ", with: "")
                .replacingOccurrences(of: "、", with: "")
                .replacingOccurrences(of: ",", with: "") {
            case "通話終了", "通話を終了", "通話を終了して", "通話を終えて", "会話を終えて",
                 "会話を終了して", "電話を切って", "ライブ会話を止めて":
                return true
            default:
                return false
            }
        }
    }

    mutating func startLive(consent: Bool, quotaReached: Bool) -> Bool {
        guard consent, !quotaReached, live == .off, !pending else { return false }
        cancel()
        live = .listening
        return true
    }

    /// Playback failed while the caller was still present. Keep only the
    /// received line for local replay, never the live conversation history.
    mutating func keepReplyForReplay() {
        guard live == .speaking, case .line = reply else { return }
        let received = reply
        cancel()
        reply = received
    }

    mutating func playbackEnded(completed: Bool = true) {
        guard live == .speaking else { return }
        // A stopped reply was not heard in full; keep the user's side only.
        if !completed, let index = exchanges.indices.last,
           let assistantBoundary = exchanges[index].firstIndex(of: "\n") {
            exchanges[index] = String(exchanges[index][..<assistantBoundary])
        }
        reply = nil
        live = .listening
    }

    private var active: Request?
    private var retry: DuetInput?
    private(set) var reply: DuetAnswer?
    var pending: Bool { active != nil }
    var failed: Bool { retry != nil }

    mutating func begin(_ input: DuetInput, consent: Bool, quotaReached: Bool,
                        privateCall: Bool = false) -> Request? {
        guard consent, !pending, live == .off || live == .listening,
              !input.text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
              input.text.unicodeScalars.count <= 1000, !quotaReached || input == retry else { return nil }
        var input = input
        if live == .listening {
            input.liveHistory = exchanges.joined(separator: "\n")
            live = .waiting
        }
        let request = Request(input: input, charge: input != retry, privateCall: privateCall || live == .waiting)
        active = request
        reply = nil
        retry = nil
        return request
    }

    mutating func cancel() { self = DuetPolicy() }

    @discardableResult
    mutating func finish(_ id: UUID, reply: DuetAnswer?, canPlay: Bool = false) -> String? {
        guard let request = active, request.id == id else { return nil }
        active = nil
        if live == .waiting {
            guard canPlay, let reply else { cancel(); return nil }
            guard case .line(_, let line) = reply else {
                live = .listening
                return nil
            }
            // Four role-labelled snippets, including separators, fit in 800 Unicode scalars.
            func snippet(_ text: String) -> String {
                String(text.unicodeScalars.prefix(190)).split(whereSeparator: { $0.isNewline }).joined(separator: " ")
            }
            exchanges.append("Human: \(snippet(request.input.text))\nAnicca: \(snippet(line))")
            exchanges = Array(exchanges.suffix(2))
            live = .speaking
        }
        retry = reply == nil ? request.input : nil
        self.reply = reply
        guard request.privateCall, canPlay, case .line(_, let line) = reply else { return nil }
        return line
    }

    static func decode(_ data: Data) -> DuetAnswer? {
        guard let r = try? JSONDecoder().decode(Response.self, from: data),
              r.duet, r.simulated, r.degraded != true else { return nil }
        if r.choice == "pass" { return .silence }
        guard let style = DuetStyle(rawValue: r.choice), style != .auto,
              let line = r.reply?.trimmingCharacters(in: .whitespacesAndNewlines),
              !line.isEmpty, line.count <= 360 else { return nil }
        return .line(style, line)
    }
}
