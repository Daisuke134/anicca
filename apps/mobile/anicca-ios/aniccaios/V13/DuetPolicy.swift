import Foundation

enum DuetStyle: String, CaseIterable {
    case auto, comic, encourage, listen
}

struct DuetInput: Equatable {
    let text: String
    let style: DuetStyle
    let lang: String
    var context: [String: String] { ["lang":lang, "duet_style":style.rawValue] }
}

enum DuetAnswer: Equatable {
    case line(DuetStyle, String)
    case silence
}

struct DuetPolicy {
    private struct Response: Decodable {
        let duet: Bool
        let simulated: Bool
        let degraded: Bool?
        let choice: String
        let reply: String?
    }
    struct Request {
        let id = UUID()
        let input: DuetInput
        let charge: Bool
    }
    private var active: Request?
    private var retry: DuetInput?
    private(set) var reply: DuetAnswer?
    var pending: Bool { active != nil }
    var failed: Bool { retry != nil }

    mutating func begin(_ input: DuetInput, consent: Bool, quotaReached: Bool) -> Request? {
        guard consent, !pending, !input.text.isEmpty, input.text.unicodeScalars.count <= 1000,
              !quotaReached || input == retry else { return nil }
        let request = Request(input: input, charge: input != retry)
        active = request
        reply = nil
        retry = nil
        return request
    }

    mutating func cancel() { self = DuetPolicy() }

    mutating func finish(_ id: UUID, reply: DuetAnswer?) {
        guard let request = active, request.id == id else { return }
        active = nil
        retry = reply == nil ? request.input : nil
        self.reply = reply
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
