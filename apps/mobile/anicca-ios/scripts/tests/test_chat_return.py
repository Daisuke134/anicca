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


class ChatReturn(unittest.TestCase):
    def test_capture_requires_cleared_draft_after_reply(self):
        after = FLOW.split("takeScreenshot: 16b-chat-reply", 1)[1].split("takeScreenshot: 17-", 1)[0]
        self.assertIn('assertNotVisible: { id: "v13-chat-send" }', after)
        self.assertIn('visible: { id: "v13-chat-input" }', after)
        self.assertIn('visible: { id: "v13-voice-call" }', after)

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
        client = (ROOT / "aniccaios/V13/ChatClient.swift").read_text()
        outbox = client[client.index("enum ComedyFormat:"):]
        safety = (ROOT / "aniccaios/V13/CrisisSupport.swift").read_text()
        for name in ("CrisisSupport", "MedicineSupport"):
            body = safety[safety.index(f"enum {name}"):]
            outbox += body[:body.index("\n}\n") + 3]
        test = r'''
import Foundation
''' + outbox + r'''
struct Binding<T> { let get: () -> T; let set: (T) -> Void }
final class Probe {
    var outbox = ChatOutbox()
    var active = true, focused = true, showQuotaNotice = false, limited = false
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
for urgent in ["死にたい", "うつの薬をやめたい"] {
    let person = Probe()
    person.limited = true
    person.draft = urgent
    person.enter()
    precondition(!person.showQuotaNotice && person.count == 0 && person.draft.isEmpty, "a plan notice came before help")
}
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
    let stopped = Probe()
    stopped.limited = true
    _ = stopped.outbox.begin(ChatTurn(text: "先の質問", context: [:], replyTo: nil))
    stopped.edit("返信不要？")
    stopped.enter()
    precondition(stopped.showQuotaNotice && stopped.draft == "返信不要？" && stopped.outbox.pending == 1)
    stopped.edit("返信不要")
    let field = stopped.field(), sendStop = stopped.submitter()
    if keyFirst { sendStop() } else { field.set("返信不要\n") }
    precondition(stopped.outbox.pending == 0 && stopped.draft.isEmpty)
    stopped.limited = false
    stopped.edit("次の下書き")
    if keyFirst { field.set("返信不要\n") } else { sendStop() }
    precondition(stopped.count == 0 && stopped.draft == "次の下書き")
    let idle = Probe()
    idle.limited = true
    idle.edit("返信不要")
    idle.enter()
    precondition(idle.showQuotaNotice && idle.count == 0 && idle.draft == "返信不要")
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
precondition(p.count == 1 && p.draft.isEmpty && !p.showQuotaNotice)
'''
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'Replay.swift'
            path.write_text(test)
            run = subprocess.run(['swift', str(path)], text=True, capture_output=True)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
