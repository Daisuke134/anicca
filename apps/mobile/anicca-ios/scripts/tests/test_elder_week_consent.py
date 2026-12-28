"""Compile the app's actual weekly reservation and transport. No network or device account."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

V13 = Path(__file__).resolve().parents[2] / "aniccaios/V13"

SWIFT = r'''
import Foundation
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif
enum ManagerConfig { static let baseURL = URL(string: "https://example.invalid") }
@MainActor final class AppState {
    static let shared = AppState()
    var chatGeneration = UUID()
}
@MainActor struct DailyWordPlan {
    static var current: DailyWordPlan?
    var own: [Int]?
}
struct Day {
    var minutes: Int? = 12
    var deeds: Int? = 0
    var precepts = [0:true, 1:false]
}
struct PracticeLog { var days = ["2026-12-28":Day()] }
@MainActor enum Mock {
    static var owner = "one", day = "2026-12-29"
    static var memory = ElderMemory()
    static var at = "", sends = 0, daily = 0
    static var log: PracticeLog? = PracticeLog()
    static func change(_ when: String) {
        if at == when + "-owner" { owner = "two" }
        if at == when + "-week" { memory.weekConsent = UUID() }
        if at == when + "-revoked" { memory.lots = false }
        if at == when + "-renewed" { memory.lots = false; memory.lots = true }
        if at == when + "-generation" { AppState.shared.chatGeneration = UUID() }
        if at == when + "-hard" { memory.hardDay = day }
        if at == when + "-manual" { DailyWordPlan.current = .init(own: [60]) }
        if at == when + "-next" { day = "2026-12-30" }
        if at == when + "-lang" { L10n.lang = "es" }
        if at == when + "-worry" { memory.worry = "words" }
    }
}
extension ElderMemory {
    @MainActor static func load(for owner: String?) -> Self { Mock.memory }
}
@MainActor struct FakeSession {
    func data(for req: URLRequest) async throws -> (Data, URLResponse) {
        precondition(req.url?.path == "/manager/elder-plan" && req.httpMethod == "POST")
        let body = try JSONSerialization.jsonObject(with: req.httpBody!) as! [String:Any]
        let entries = body["week"] as! [Any]
        precondition(body.count == 5 && entries.count == 7 && body["worry"] as? String == "work")
        let last = entries.last as! [String:Any]
        precondition(last["minutes"] as? Int == 12 && last["kept"] is NSNull && last["deed"] as? Int == 0)
        Mock.sends += 1
        let retry = Mock.at.hasPrefix("retry") && Mock.sends == 1
        Mock.change(retry ? "retryResponse" : "answer")
        if Mock.at == "offline" { throw URLError(.notConnectedToInternet) }
        let response = HTTPURLResponse(url: req.url!, statusCode: retry ? 401 : Mock.at == "denied" ? 403 : 200,
                            httpVersion: nil, headerFields: nil)!
        if Mock.at == "broken" { return (Data("{}".utf8), response) }
        let reply = try JSONSerialization.data(withJSONObject: ["language":"ja", "start":"2026-12-29",
                      "sermons":Array(ElderPath.sermons.prefix(7))] as [String:Any])
        return (reply, response)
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
        return refresh ? "two" : "one"
    }
    // CLIENT
}
@MainActor enum ElderRecord {
    static var asking = false
    static var unsavedPlan: (generation: UUID, day: String)?
    static func dayKey() -> String { Mock.day }
    static func log() -> PracticeLog? { Mock.log }
    static func askPlan() { Mock.daily += 1 }
    static func updateMemory(_ change: (inout ElderMemory) -> Void) -> Bool {
        if Mock.at == "refused" || (Mock.at == "unsaved" && Mock.sends > 0) { return false }
        change(&Mock.memory)
        return true
    }
    // REQUEST
}
@main enum Test {
    @MainActor static func main() async {
        func run() async {
            ElderRecord.choosePlan()
            while ElderRecord.asking { await Task.yield() }
        }
        func check(_ at: String, _ sends: Int, _ saved: Bool) async {
            Mock.owner = "one"
            Mock.day = "2026-12-29"
            Mock.memory = ElderMemory()
            Mock.memory.worry = "work"
            Mock.memory.lots = true
            Mock.memory.weekConsent = UUID()
            Mock.memory.weekJoined = at == "first" ? Mock.day : "2026-12-27"
            Mock.log = PracticeLog()
            DailyWordPlan.current = nil
            AppState.shared.chatGeneration = UUID()
            Mock.sends = 0
            Mock.daily = 0
            Mock.at = at
            L10n.lang = "ja"
            if at == "legacy" { Mock.memory.weekConsent = nil }
            if at == "empty" { Mock.log = nil }
            if at == "unsupported" { L10n.lang = "ko" }
            if at == "earlier" { Mock.memory.planAsked = Mock.day }
            Mock.change("before")
            ElderRecord.choosePlan()
            Mock.change("task")
            while ElderRecord.asking { await Task.yield() }
            let expectedDaily = at == "legacy" ? 1 : 0
            if Mock.sends != sends || (Mock.memory.weekReply != nil) != saved || Mock.daily != expectedDaily {
                print(at, Mock.sends, Mock.daily, Mock.memory.weekReply != nil)
            }
        }
        await check("normal", 1, true)
        await run()
        Mock.day = "2026-12-30"
        Mock.log?.days[Mock.day] = Day()
        await run()
        precondition(Mock.sends == 1 && Mock.daily == 0)
        Mock.memory.weekPractice = Data([1])
        Mock.memory.lots = false
        precondition(Mock.memory.weekReply == nil && Mock.memory.weekPractice == nil &&
                     Mock.memory.weekConsent == nil && Mock.memory.weekStart == nil)
        await check("retry", 2, true)
        for at in ["first", "legacy", "refused", "unsupported", "empty", "earlier", "before-hard", "before-manual"] {
            await check(at, 0, false)
        }
        for at in ["denied", "broken", "unsaved"] {
            await check(at, 1, false)
            await run()
            precondition(Mock.sends == 1 && Mock.daily == 0)
        }
        for cause in ["owner", "revoked", "renewed", "generation", "hard", "manual", "next", "lang", "worry", "week"] {
            for phase in ["task", "auth", "retryResponse", "retryAuth", "answer"] {
                await check(phase + "-" + cause, ["task","auth"].contains(phase) ? 0 : 1, false)
            }
        }
        await check("offline", 1, false)
        await run()
        await run()
        precondition(Mock.sends == 2 && Mock.memory.weekReply == nil)
        await check("offline", 1, false)
        L10n.lang = "es"
        await run()
        if Mock.sends != 1 { print("retry changed its language"); return }
        L10n.lang = "ja"
        Mock.at = "restored"
        await run()
        precondition(Mock.sends == 2 && Mock.memory.weekReply != nil)
    }
}
'''


class WeekConsent(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swiftc"), "requires Swift")
    def test_reservation_and_owner(self):
        chat = (V13 / "ChatClient.swift").read_text()
        client = chat[chat.index("    enum PlanAnswer"):chat.index("\n    }\n", chat.index("func elderPlan(")) + 6]
        record = (V13 / "Elder/ElderRecord.swift").read_text()
        self.assertTrue("ElderRecord.choosePlan()" in (V13 / "OnboardingState.swift").read_text())
        request = record[record.index("    static func choosePlan()"):record.index("    private static var asking")]
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "test.swift"
            binary = Path(temp) / "test"
            source.write_text(SWIFT.replace("// CLIENT", client).replace("// REQUEST", request))
            app = [V13 / p for p in ["Elder/ElderPath.swift", "Elder/ElderRelief.swift",
                                     "Elder/ElderWeek.swift", "OnboardingConfig.swift"]]
            built = subprocess.run(["swiftc", "-swift-version", "5", "-parse-as-library", *app, source, "-o", binary],
                                   capture_output=True, text=True)
            self.assertEqual(built.returncode, 0, built.stderr[:1800])
            result = subprocess.run([binary], capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr[:800])
            self.assertEqual(result.stdout.strip(), "")
