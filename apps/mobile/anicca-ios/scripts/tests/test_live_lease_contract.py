"""Host Swift check of the exact decoded broker reply, not a provider call or UI test."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SESSION = ROOT / "aniccaios/V13/LiveVoiceSession.swift"
VOICE = ROOT / "aniccaios/V13/VoiceDuet.swift"


class LiveLeaseContractTest(unittest.TestCase):
    def test_no_mic_before_bound_lease_and_expiry_has_explicit_message(self):
        code = SESSION.read_text()
        on = code.index("track.isEnabled = true")
        self.assertLess(code.index("guard clock.now < callDeadline"), on)
        self.assertIn("teardown(phase: .expired)", code)
        self.assertIn("case .expired:", VOICE.read_text())

    def test_send_only_after_current_start_and_transport(self):
        code = SESSION.read_text()
        callback = code.split("didReceiveMessageWith buffer:", 1)[1].split("struct LiveVoiceLease", 1)[0]
        self.assertNotIn("self.phase = .connected", callback)
        self.assertLess(callback.index("== identity else { return }"), callback.index("self.sessionStarted = true"))
        self.assertIn("sessionStarted = false", code.split("private func teardown", 1)[1])
        self.assertEqual(code.count("track.isEnabled = true"), 1)
        loop = code.split("while clock.now < callDeadline {", 1)[1].split("try await clock.sleep", 1)[0]
        self.assertLess(loop.index("try check("), loop.index("track.isEnabled = true"))
        self.assertIn("sessionStarted, channel.readyState == .open", loop)
        self.assertIn("case .connected, .completed:", loop)
        self.assertIn("phase = .connected", loop)

    def test_stop_armed_before_sdp_check_and_taken_once_after_mute(self):
        code = SESSION.read_text()
        self.assertLess(code.index("pendingStop = notify"), code.index("result.answer_sdp.hasPrefix"))
        self.assertIn("if generation != id || Task.isCancelled", code)
        teardown = code.split("private func teardown", 1)[1].split("nonisolated func", 1)[0]
        self.assertLess(teardown.index("track.isEnabled = false"), teardown.index("pendingStop = nil"))
        self.assertLess(teardown.index("pendingStop = nil"), teardown.index("notify?()"))
        self.assertIn('appendingPathComponent("manager/voice/live/stop")', code)

    @unittest.skipUnless(shutil.which("swift"), "host Swift toolchain not available")
    def test_start_request_outlasts_relay_but_is_bounded(self):
        code = SESSION.read_text()
        start = code.index("var request = URLRequest(", code.index("private func brokerAnswer("))
        end = code.index("config.waitsForConnectivity", start)
        probe = r'''
import Foundation
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif
struct Client { let baseURL = URL(string: "https://example.invalid")! }
let client = Client(), sdp = "fixture", locale = "en", credential = "fixture"
''' + code[start:end] + '''
print(Int(request.timeoutInterval), Int(config.timeoutIntervalForResource))
'''
        result = subprocess.run(["swift", "-"], input=probe, capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "18 18")

    @unittest.skipUnless(shutil.which("swiftc"), "host Swift toolchain not available")
    def test_native_monotonic_bound_and_bad_json(self):
        code = SESSION.read_text()
        start = code.index("struct LiveVoiceLease: Decodable {")
        end = code.index("\n}\n", start) + len("\n}\n")
        swift = (
            r'''
import Foundation

@main struct Contract {
    static func main() throws {
        let started = ContinuousClock.now
        let valid = Data(#"{"answer_sdp":"v=0","session_id":"s","remaining_ms":47000}"#.utf8)
        let reply = try JSONDecoder().decode(LiveVoiceLease.self, from: valid)
        precondition(reply.deadline(requestStarted: started, now: started + .seconds(2)) == started + .seconds(47))
        precondition(reply.deadline(requestStarted: started, now: started + .seconds(47)) == nil)
        precondition(reply.deadline(requestStarted: started, now: started + .seconds(49)) == nil)
        for invalid in ["0", "-1", "60001", "1.5", "\"25\"", "true"] {
            let bytes = Data(("{\"answer_sdp\":\"v=0\",\"session_id\":\"s\",\"remaining_ms\":" + invalid + "}").utf8)
            let decoded = try? JSONDecoder().decode(LiveVoiceLease.self, from: bytes)
            precondition(decoded?.deadline(requestStarted: started, now: started) == nil)
        }
        for (limit, remaining, expected) in [(300,300000,true), (120,120000,true), (1,1000,true),
                                             (0,1000,false), (301,1000,false), (120,120001,false), (300,300001,false)] {
            let bytes = Data(#"{"answer_sdp":"v=0","session_id":"s","remaining_ms":\#(remaining),"max_seconds":\#(limit)}"#.utf8)
            let lease = try JSONDecoder().decode(LiveVoiceLease.self, from: bytes)
            let deadline = lease.deadline(requestStarted: started, now: started)
            precondition(deadline == (expected ? started + .milliseconds(remaining) : nil))
        }
        let legacy = Data(#"{"answer_sdp":"v=0","session_id":"s"}"#.utf8)
        precondition((try? JSONDecoder().decode(LiveVoiceLease.self, from: legacy)) == nil)
    }
}
'''
            + code[start:end]
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            src = path / "Contract.swift"
            src.write_text(swift)
            subprocess.run(["swiftc", "-parse-as-library", str(src), "-o", str(path / "contract")], check=True)
            subprocess.run([str(path / "contract")], check=True)

    @unittest.skipUnless(shutil.which("swiftc"), "host Swift toolchain not available")
    def test_stop_request_is_bound_to_member_across_token_await(self):
        code = SESSION.read_text()
        start = code.index("private struct StopPayload:")
        end = code.index("let config = URLSessionConfiguration.ephemeral", start)
        # Compile the actual validation and request construction, replacing the network sink.
        swift = r'''
import Foundation
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif
@MainActor final class ChatClient {
    enum Owner: Equatable { case member(String), guest(String) }
    var current = Owner.member("a")
    var swap = false
    var baseURL = URL(string: "https://example.invalid")!
    func identity() -> Owner { current }
    func token(forLiveMember owner: Owner) async -> String? {
        if swap { current = .member("b") }
        return "fixture"
    }
}
@main @MainActor struct Contract {
    static var requests = [URLRequest]()
    static func main() async throws {
        let client = ChatClient()
        let member = client.current
        await notifyStop(client: client, owner: member, sessionID: "s")
        client.swap = true
        await notifyStop(client: client, owner: member, sessionID: "s")
        client.swap = false
        await notifyStop(client: client, owner: member, sessionID: "s")
        client.current = .guest("a")
        await notifyStop(client: client, owner: client.current, sessionID: "s")
        precondition(requests.count == 1)
        let r = requests[0]
        precondition(r.httpMethod == "POST" && r.url?.path == "/manager/voice/live/stop")
        precondition(r.value(forHTTPHeaderField: "Authorization") == "Bearer fixture")
        let body = try JSONDecoder().decode([String:String].self, from: r.httpBody!)
        precondition(body == ["session_id":"s"])
    }
''' + code[start:end] + "requests.append(request)\n}\n}\n"
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "Stop.swift"
            src.write_text(swift)
            exe = src.with_suffix("")
            subprocess.run(["swiftc", "-parse-as-library", str(src), "-o", str(exe)], check=True)
            subprocess.run([str(exe)], check=True)
