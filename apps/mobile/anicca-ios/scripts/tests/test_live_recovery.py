"""Run the actual live conversation logic with a controlled microphone and reply."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2] / "aniccaios/V13"
STUBS = """
enum L10n {
    static let lang = "en"
    static func t6(ja:String,en:String,es:String,fr:String,de:String,ptBR:String)->String { en }
}
@MainActor enum ConsentStore { static var agreed = true }
enum Scene { case active, inactive, background }
@MainActor final class UIApplication {
    static let shared = UIApplication()
    var applicationState = Scene.active
}
@MainActor final class Audio {
    var errorMessage:String?, interruption = UUID()
    var starts = 0, line:String?, done:((Bool)->Void)?
    var end:((String?)->Void)?, partial:((String)->Void)?
    private var playbackID = UUID()
    private var onBargeIn: (() -> Bool)?
    func stopAll() {
        playbackID = UUID(); onBargeIn = nil
        end = nil; partial = nil; done = nil
    }
    func detectIndependentSpeech() -> Bool {
        guard onBargeIn?() == true else { return false }
        playbackID = UUID(); onBargeIn = nil; done = nil
        return true
    }
    func listen(lang:String,onEnd:@escaping (String?)->Void,onText:@escaping (String)->Void) {
        starts += 1; end = onEnd; partial = onText
    }
    func speak(_ text:String,lang:String,onEnd:((Bool)->Void)? = nil) {
        line = text; done = onEnd
    }
    func speakLive(_ text: String, lang: String, onBargeIn: @escaping () -> Bool,
                   onInputEnd: @escaping (String?) -> Void, onText: @escaping (String) -> Void,
                   onPlaybackEnd: @escaping (Bool) -> Void) {
        starts += 1; end = onInputEnd; partial = onText; line = text
        self.onBargeIn = onBargeIn
        let id = UUID()
        playbackID = id
        done = { [weak self] played in
            guard let self, self.playbackID == id else { return }
            self.stopAll()
            onPlaybackEnd(played)
        }
    }
}
@MainActor enum DuetTransport {
    static var calls = 0, quiet = false
    static var lastInput: DuetInput?
    static func reply(_ x:DuetInput) async ->DuetAnswer? {
        calls += 1
        lastInput = x
        return quiet ? .silence : .line(.listen,"reply")
    }
}
@MainActor enum UserDefaults {
    static var charges = 0
    struct Sink { @MainActor func set(_ n:Int,forKey:String) { UserDefaults.charges += 1 } }
    static let standard = Sink()
}
@MainActor final class Call {
    var audio = Audio(), draft = "", privateCall = false
    var voiceAutoSendAgreed = true
    var gate = DuetPolicy(), typing = false, manual = false
    var task:Task<Void,Never>?, notice:String?
    var text:String { draft.trimmingCharacters(in:.whitespacesAndNewlines) }
    var scenePhase:Scene { UIApplication.shared.applicationState }
    var quota:(key:String,count:Int,atLimit:Bool) { ("test",0,false) }
"""
MAIN = """
    func start() { startLive() }
    func cancel() { reset() }
    func takeTurn() { takeLiveTurn() }
}
@main struct Check {
    @MainActor static func main() async throws {
        for (index,line) in ["通話を終了して。","通話 終了","通話を、終了して。","会話を終えて","End the call!",
                             "HANG UP","Terminar la llamada.","Raccroche.",
                             "Anruf beenden","Encerrar a chamada"].enumerated() {
            let call = Call()
            let before = UserDefaults.charges, calls = DuetTransport.calls
            call.start()
            let callback = call.audio.end
            callback?(line)
            await call.task?.value
            callback?("stale")
            print("command",index,call.gate.live == .off && call.notice != nil
                && call.audio.starts == 1 && call.audio.line == nil && call.draft.isEmpty
                && UserDefaults.charges == before && DuetTransport.calls == calls)
        }
        DuetTransport.calls = 0
        UserDefaults.charges = 0
        let a = Call()
        a.start()
        a.audio.partial?("unfinished")
        a.audio.end?(nil)
        print("partial",a.gate.live == .off && a.manual && a.draft == "unfinished" && a.notice != nil
              && a.audio.starts == 1 && DuetTransport.calls == 0 && UserDefaults.charges == 0)
        let b = Call()
        b.start()
        b.audio.end?(nil)
        print("empty",b.gate.live == .off && b.draft.isEmpty && b.notice != nil)
        let c = Call()
        c.start()
        c.audio.partial?("unfinished")
        ConsentStore.agreed = false
        c.audio.end?(nil)
        print("revokePartial",c.draft.isEmpty && c.gate.live == .off && DuetTransport.calls == 0)
        ConsentStore.agreed = true
        DuetTransport.quiet = true
        for (index,line) in ["Please don't end the call.", "通話を終了してと言われた", "まだ切らないで。",
                             "拍手", "That was the end of the call scene."].enumerated() {
            let call = Call()
            let calls = DuetTransport.calls
            call.start()
            call.audio.end?(line)
            await call.task?.value
            print("continue",index,call.gate.live == .listening && call.audio.starts == 2
                && call.audio.line == nil && DuetTransport.calls == calls+1)
        }
        DuetTransport.quiet = false
        for scenario in ["fail","stop","revoke","inactive","interrupt","success"] {
            ConsentStore.agreed = true
            UIApplication.shared.applicationState = .active
            let d = Call()
            let calls = DuetTransport.calls, charges = UserDefaults.charges
            d.start()
            d.audio.end?("spoken")
            await d.task?.value
            let completed = d.audio.done!
            if scenario == "stop" { d.cancel() }
            if scenario == "revoke" { ConsentStore.agreed = false }
            if scenario == "inactive" { UIApplication.shared.applicationState = .inactive }
            if scenario == "interrupt" { d.audio.interruption = UUID() }
            completed(scenario == "success")
            await d.task?.value
            let success = scenario == "success"
            let visible = scenario == "fail"
            let retained = d.gate.reply == .line(.listen,"reply")
            let valid = retained == visible && d.gate.live == (success ? .listening : .off)
                && d.audio.starts == (success ? 3 : 2) && DuetTransport.calls == calls+1
                && UserDefaults.charges == charges+1 && d.audio.line == "reply"
            print(scenario,valid)
        }
        ConsentStore.agreed = true
        UIApplication.shared.applicationState = .active
        let notAgreed = Call()
        notAgreed.voiceAutoSendAgreed = false
        notAgreed.start()
        print("firstUse", notAgreed.gate.live == .off && notAgreed.audio.starts == 0)
        for scenario in ["takeTurn", "revokeDuringPlayback", "inactiveDuringPlayback"] {
            ConsentStore.agreed = true
            UIApplication.shared.applicationState = .active
            let call = Call()
            let requestsBefore = DuetTransport.calls, chargesBefore = UserDefaults.charges
            call.start()
            call.audio.end?("first turn")
            await call.task?.value
            let stalePlayback = call.audio.done!
            if scenario == "revokeDuringPlayback" { ConsentStore.agreed = false }
            if scenario == "inactiveDuringPlayback" { UIApplication.shared.applicationState = .inactive }
            call.takeTurn()
            stalePlayback(true)
            await call.task?.value
            let canRetake = scenario == "takeTurn"
            let valid = call.gate.live == (canRetake ? .listening : .off)
                && call.audio.starts == (canRetake ? 3 : 2)
                && DuetTransport.calls == requestsBefore+1 && UserDefaults.charges == chargesBefore+1
            if canRetake {
                call.audio.end?("second turn")
                await call.task?.value
                print(scenario, valid && DuetTransport.lastInput?.liveHistory == "Human: first turn")
            } else {
                print(scenario, valid)
            }
        }
        ConsentStore.agreed = true
        UIApplication.shared.applicationState = .active
        let automatic = Call()
        let networkBefore = DuetTransport.calls
        automatic.start()
        automatic.audio.end?("first question")
        await automatic.task?.value
        let pendingCapture = automatic.audio.end
        let stalePlayback = automatic.audio.done
        let stoppedOutput = automatic.audio.detectIndependentSpeech()
        stalePlayback?(true)
        automatic.audio.partial?("second")
        let keptMic = automatic.audio.starts == 2 && automatic.gate.live == .listening
            && automatic.draft == "second" && DuetTransport.calls == networkBefore + 1
        pendingCapture?("second question")
        await automatic.task?.value
        print("automaticBarge", stoppedOutput && keptMic && DuetTransport.calls == networkBefore + 2
              && DuetTransport.lastInput?.liveHistory == "Human: first question")
    }
}
"""


@unittest.skipIf((ROOT / "LiveVoiceSession.swift").exists(), "Legacy on-device call repeater; native WebRTC has a separate contract")
class LiveRecovery(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swiftc"), "Swift compiler unavailable")
    def test_audio_and_reply_transitions(self):
        view = (ROOT / "VoiceDuet.swift").read_text()
        code = (ROOT / "DuetPolicy.swift").read_text() + "\n" + STUBS
        code += view[view.index("    private func reset("):view.index("    private var quota:")]
        body = view[view.index("    private var canContinue:"):view.index("\n}\n\nprivate enum DuetTransport")]
        # SwiftUI's value type is replaced by a mutable test host. Capture it explicitly.
        for old in ["{ line in", "{ transcript in", "{ played in", "onBargeIn: {"]:
            replacement = old.replace("{ ", "{ [self] ") if old.endswith("in") else old + " [self] in"
            body = body.replace(old, replacement)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "Recovery.swift"
            path.write_text(code + body + MAIN)
            exe = Path(d) / "replay"
            subprocess.run(["swiftc", "-parse-as-library", str(path), "-o", str(exe)], check=True, timeout=90)
            out = subprocess.check_output([str(exe)], text=True, timeout=12)
        self.assertEqual(len(out.splitlines()), 29)
        self.assertNotIn("false", out)
