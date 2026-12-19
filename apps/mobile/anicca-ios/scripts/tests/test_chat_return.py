"""Replay both Return callback orders in the Swift input binding, with transport stubbed."""
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
VIEW = (ROOT / "aniccaios/V13/ChatView.swift").read_text()
FLOW = (ROOT / "maestro/v13-live-capture/capture.yaml").read_text()
CONFIG = (ROOT / "aniccaios/V13/OnboardingConfig.swift").read_text()


class ChatReturn(unittest.TestCase):
    def test_limit_does_not_open_a_plan_sheet_or_consume_the_draft(self):
        send = VIEW.split("    private func send(editor:", 1)[1].split("    private func ", 1)[0]
        before_post = send.split("        quotaCount()", 1)[0]
        self.assertIn("if quotaReached() { showQuotaNotice = true; return }", before_post)
        self.assertNotIn("showGate = true", send)
        self.assertNotIn('draft = ""', before_post)
        self.assertIn("if showQuotaNotice && quotaReached()", VIEW)
        self.assertIn('v13-chat-limit-plans', VIEW)

    def test_comedy_does_not_require_a_separate_chat_mode(self):
        menu = VIEW.split("    private var addMenu:", 1)[1].split("    private func send(", 1)[0]
        self.assertNotIn("confirmationDialog", menu)
        self.assertNotIn("requestComedy", VIEW)
        self.assertIn('"intervention_channel": "chat"', VIEW)

    def test_normal_onboarding_does_not_require_a_plan_choice(self):
        self.assertIn('UserDefaults.standard.bool(forKey: "ANICCA_CAPTURE_ONBOARDING_PAYWALL")', CONFIG)
        self.assertNotRegex(CONFIG, r"static var showPaywall\s*=\s*true")
        self.assertIn('arguments.contains("--screenshot-paywall")', CONFIG)
        self.assertIn('ANICCA_CAPTURE_ONBOARDING_PAYWALL: "YES"', FLOW)

    def test_capture_requires_cleared_draft_after_reply(self):
        after = FLOW.split("takeScreenshot: 16b-chat-reply", 1)[1].split("takeScreenshot: 17-", 1)[0]
        self.assertIn('assertNotVisible: { id: "v13-chat-send" }', after)
        self.assertIn('visible: { id: "v13-chat-dictate" }', after)

    @unittest.skipUnless(shutil.which('swift'), 'Swift toolchain unavailable')
    def test_return_event_orders(self):
        binding = VIEW[VIEW.index("private var composerText:"):VIEW.index("private var inputBar:")]
        binding = binding.replace("get: { draft }", "get: { [self] in draft }").replace("set: { edited in", "set: { [self] edited in")
        self.assertIn('.id(composerID)', VIEW)
        submit = re.search(r'\.onSubmit \{ \[editor = composerID\] in (send\(.*?\)) \}', VIEW).group(1)
        start = VIEW.index('private func send(')
        send = VIEW[start:VIEW.index('let replyTo = stimulusId', start)]
        marker = '\n'.join(line.replace('@State ', '') for line in VIEW.splitlines()
                           if '@State private var composerID' in line)
        test = r'''
import Foundation
struct Binding<T> { let get: () -> T; let set: (T) -> Void }
final class Probe {
    var active = true, focused = true, dictating = false, showQuotaNotice = false, limited = false
    var count = 0, draft = "こんにちは"
    func quotaReached() -> Bool { limited }
    func quotaCount() { count += 1 }
''' + marker + '\n' + binding + '\n' + send + '''
    }
    func field() -> Binding<String> { composerText }
    func enter() { submitter()() }
    func submitter() -> () -> Void { { [self, editor = composerID] in ''' + submit + ''' } }
    func edit(_ text: String) { composerText.set(text) }
}
''' + r'''
let inactive = Probe()
inactive.active = false
inactive.enter()
precondition(inactive.count == 0 && inactive.draft == "こんにちは")
let repeated = Probe()
let oldField = repeated.field()
oldField.set("こんにちは\n")
oldField.set("こんにちは\n")
if repeated.count != 1 || !repeated.draft.isEmpty { print("old field restored a submitted message"); exit(1) }
for keyFirst in [true,false] {
    let p = Probe()
    let old = p.field(), enter = p.submitter()
    if keyFirst { enter() }
    old.set("こんにちは\n")
    if !keyFirst { enter() }
    if p.count != 1 || !p.draft.isEmpty { print("stale input or duplicate send"); exit(1) }
    p.edit("次の下書き")
    old.set("こんにちは")
    enter()
    precondition(p.count == 1 && p.draft == "次の下書き")
    p.edit("こんにちは")
    p.enter()
    precondition(p.count == 2 && p.draft.isEmpty)
    p.edit("一行目\n二行目\n")
    precondition(p.count == 2 && p.draft == "一行目\n二行目\n")
}
let paste = Probe()
paste.enter()
paste.edit("こんにちは\n")
precondition(paste.draft == "こんにちは\n" && paste.count == 1)
let p = Probe()
p.limited = true
p.enter()
p.edit("こんにちは\n")
precondition(p.count == 0 && p.showQuotaNotice && p.draft == "こんにちは")
p.limited = false
p.enter()
precondition(p.count == 1 && !p.showQuotaNotice && p.draft.isEmpty)
p.edit("あ")
p.dictating = true
p.enter()
precondition(p.count == 1)
'''
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'Replay.swift'
            path.write_text(test)
            run = subprocess.run(['swift', str(path)], text=True, capture_output=True)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
