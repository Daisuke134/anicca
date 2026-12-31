"""Exercise askPlan and the HTTP loop with a synthetic session. No accounts or network."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

V13 = Path(__file__).resolve().parents[2] / "aniccaios/V13"

FAKES = r'''
import Foundation
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif
enum L10n { static let lang = "ja" }
enum ManagerConfig { static let baseURL = URL(string: "https://example.invalid") }
@MainActor final class AppState {
    static let shared = AppState()
    var chatGeneration = UUID()
}
@MainActor struct DailyWordPlan {
    static var current: DailyWordPlan?
    var own: Int?
}
struct ElderPlan: Codable { var day, lang: String?; var isFit: Bool { true } }
@MainActor struct ElderMemory {
    var lots = true, hard = false
    var lotRevision: UUID?
    var planAsked: String?
    var plan: ElderPlan?
    static func load(for owner: String?) -> Self { Mock.memory }
    func asksPlan(on day: String) -> Bool { lots && !hard && day != planAsked }
}
@MainActor enum V13Analytics { static func planned(_ plan: ElderPlan, practiceDays: Int) { Mock.planned += 1 } }
@MainActor enum ReminderPlanner { static func scheduleNextDays() { Mock.schedules += 1 } }

@MainActor enum Mock {
    static var owner = "one", day = "2026-12-29"
    static var memory = ElderMemory()
    static var at = "", sends = 0, planned = 0, schedules = 0
    static func change(_ when: String) {
        if at == when + "-owner" { owner = "two" }
        if at == when + "-revoked" { memory.lots = false }
        if at == when + "-renewed" { memory.lotRevision = UUID() }
        if at == when + "-generation" { AppState.shared.chatGeneration = UUID() }
        if at == when + "-hard" { memory.hard = true }
        if at == when + "-manual" { DailyWordPlan.current = .init(own: 1) }
        if at == when + "-next" { day = "2026-12-30" }
    }
}
@MainActor struct FakeSession {
    func data(for req: URLRequest) async throws -> (Data, URLResponse) {
        precondition(req.url?.path == "/manager/elder-plan")
        precondition(req.httpBody == Data("{}".utf8))
        Mock.sends += 1
        let retry = Mock.at.hasPrefix("retry") && Mock.sends == 1
        Mock.change(retry ? "retryResponse" : "answer")
        return (Data("{}".utf8), HTTPURLResponse(url: req.url!, statusCode: retry ? 401 : 200,
                httpVersion: nil, headerFields: nil)!)
    }
}
@MainActor struct ChatClient {
    typealias Owner = String
    let baseURL: URL
    let session = FakeSession()
    static func currentOwner() -> Owner? { Mock.owner }
    func identity() -> Owner? { Mock.owner }
    func credential(for owner: Owner, refresh: Bool) async -> String? {
        Mock.change(refresh ? "retryAuth" : "auth")
        return refresh ? "second" : "first"
    }
    // INSERT_CLIENT
}
@MainActor enum ElderRecord {
    static func dayKey() -> String { Mock.day }
    static func updateMemory(_ edit: (inout ElderMemory) -> Void) -> Bool {
        var next = Mock.memory
        edit(&next)
        guard Mock.at != "refused" else { return false }
        Mock.memory = next
        return true
    }
    // INSERT_RECORD
}
@main enum Test {
    @MainActor static func main() async {
        var failures: [String] = []
        func check(_ change: String, _ count: Int, _ saved: Bool) async {
            Mock.owner = "one"
            Mock.day = "2026-12-29"
            Mock.memory = ElderMemory()
            DailyWordPlan.current = nil
            AppState.shared.chatGeneration = UUID()
            Mock.sends = 0
            Mock.planned = 0
            Mock.schedules = 0
            Mock.at = change
            ElderRecord.askPlan()
            Mock.change("task")
            while ElderRecord.asking { await Task.yield() }
            if Mock.sends != count || (Mock.memory.plan != nil) != saved ||
                    (Mock.memory.planAsked != nil) != saved ||
                    Mock.planned != (saved ? 1 : 0) || Mock.schedules != (saved ? 1 : 0) {
                failures.append("\(change) sent=\(Mock.sends) saved=\(Mock.memory.plan != nil)")
            }
        }
        await check("normal", 1, true)
        await check("retry", 2, true)
        for reset in ["newDay", "newGeneration"] {
            await check("refused", 1, false)
            Mock.at = "normal"
            ElderRecord.askPlan()
            while ElderRecord.asking { await Task.yield() }
            if Mock.sends != 1 || Mock.planned != 0 || Mock.schedules != 0 || Mock.memory.plan != nil {
                failures.append("repeated request or side effect after failed save")
            }
            if reset == "newDay" { Mock.day = "2026-12-30" } else { AppState.shared.chatGeneration = UUID() }
            ElderRecord.askPlan()
            while ElderRecord.asking { await Task.yield() }
            if Mock.sends != 2 || Mock.planned != 1 || Mock.schedules != 1 || Mock.memory.planAsked != Mock.day {
                failures.append("storage failure blocked a later day or person")
            }
        }
        for event in ["owner", "revoked", "renewed", "generation", "hard", "manual", "next"] {
            for stage in ["task", "auth", "retryAuth", "retryResponse", "answer"] {
                await check(stage + "-" + event, ["task", "auth"].contains(stage) ? 0 : 1, false)
            }
        }
        print(failures.joined(separator: "\n"))
    }
}
'''


class ElderPlanConsent(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swiftc"), "requires Swift")
    def test_no_cross_account_send_or_use_after_withdrawal(self):
        chat = (V13 / "ChatClient.swift").read_text()
        client = chat[chat.index("    enum PlanAnswer"):chat.index("\n    }\n", chat.index("func elderPlan(")) + 6]
        source = (V13 / "Elder/ElderRecord.swift").read_text()
        request = source[source.index("    private static var asking"):source.index("    static func remember(")]
        request = request.replace("private static var asking", "static var asking", 1)
        # Stub only the precept/history calculation, covered by test_elder_precepts.py.
        request = (request[:request.index("let practice = current")] +
                   "let practice = (practiceDays: 3, other: 0)\nlet known: [String: Any] = [:]\n" +
                   request[request.index("\n", request.index("let known = memory.known")):])
        program = FAKES.replace("// INSERT_CLIENT", client).replace("// INSERT_RECORD", request)
        with tempfile.TemporaryDirectory() as temp:
            code = Path(temp) / "consent.swift"
            binary = Path(temp) / "test"
            code.write_text(program)
            compiled = subprocess.run(["swiftc", "-swift-version", "6", "-parse-as-library",
                                       str(code), "-o", str(binary)], capture_output=True, text=True)
            self.assertEqual(compiled.returncode, 0, compiled.stderr[:1800])
            checked = subprocess.run([str(binary)], capture_output=True, text=True, timeout=20)
            self.assertEqual(checked.returncode, 0, checked.stderr)
            self.assertFalse(checked.stdout.strip(), checked.stdout)


if __name__ == "__main__":
    unittest.main()
