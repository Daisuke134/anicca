"""All-beings metta in seven languages, and free dana recorded on the device only.

The metta must end with every living being in all seven languages (ALL-BEINGS-AND-PRECEPTS.md B2).
A one-minute kind sit must still say the last line. Dana is recorded on the device and never sent;
the guardian pages are optional external links and nothing is paid inside the app.
"""
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

V13 = Path(__file__).resolve().parents[2] / "aniccaios/V13"
ELDER = V13 / "Elder"
VOICE = ELDER / "Voice"
LATIN_LANGS = ("en", "es", "fr", "de", "pt-BR", "ko")
ALL = ("ja", "en", "es", "fr", "de", "pt-BR", "ko")


class AllBeingsMettaTests(unittest.TestCase):
    def setUp(self):
        self.lines = {r["id"]: r for r in json.loads((ELDER / "elder-script.json").read_text(encoding="utf-8"))}

    def test_four_stages_end_with_every_living_being_in_seven_languages(self):
        phrases = {
            "ja": "生きとし生けるもの", "en": "all living beings", "es": "todos los seres vivos",
            "fr": "tous les êtres vivants", "de": "alle Lebewesen", "pt-BR": "todos os seres vivos",
            "ko": "살아 있는 모든 것",
        }
        for ident in ("sit.kind.1", "sit.kind.2", "sit.kind.3", "sit.kind.4"):
            self.assertIn(ident, self.lines)
        for lang in ALL:
            self.assertIn(phrases[lang].lower(), self.lines["sit.kind.4"][lang].lower(), lang)
        # Stage 2 says a person or an animal; stage 3 names animals, birds, fish, insects.
        self.assertIn("animal", self.lines["sit.kind.2"]["en"].lower())
        self.assertIn("animal", self.lines["sit.kind.2"]["es"].lower())
        for word in ("animals", "birds", "fish", "insects"):
            self.assertIn(word, self.lines["sit.kind.3"]["en"].lower())

    def test_every_metta_line_has_the_elder_voice_in_seven_languages(self):
        for lang in ALL:
            for ident in ("sit.kind.1", "sit.kind.2", "sit.kind.3", "sit.kind.4"):
                path = VOICE / f"elder_{lang}_{ident.replace('.', '_')}.m4a"
                self.assertTrue(path.exists(), path.name)
                self.assertGreater(path.stat().st_size, 5000, path.name)

    @unittest.skipUnless(shutil.which("swift"), "needs Swift")
    def test_a_short_kind_sit_still_says_the_last_line(self):
        path = (ELDER / "ElderPath.swift").read_text(encoding="utf-8")
        start = path.index("    static func cues(")
        body = path[start:path.index("\n    }\n", start) + 7]
        code = """
import Foundation
struct ElderLine { let id: String }
struct ElderScript {
    static func ids(_ prefix: String, in lines: [String: ElderLine]) -> [String] {
        var found: [String] = []
        while lines["\\(prefix).\\(found.count + 1)"] != nil { found.append("\\(prefix).\\(found.count + 1)") }
        return found
    }
}
enum ElderPath {
    struct Cue: Equatable { let second: Double; let id: String }
""" + body + """
}
let ids = ["sit.kind.1", "sit.kind.2", "sit.kind.3", "sit.kind.4"]
let lines = Dictionary(uniqueKeysWithValues: ids.map { ($0, ElderLine(id: $0)) })
let length: (String) -> Double = { _ in 13.0 }
let one = ElderPath.cues(kind: "kind", minutes: 1, lines: lines, length: length)
let three = ElderPath.cues(kind: "kind", minutes: 3, lines: lines, length: length)
let five = ElderPath.cues(kind: "kind", minutes: 5, lines: lines, length: length)
if one.last?.id != "sit.kind.4" { print("FAIL one-minute last: " + (one.last?.id ?? "none")); exit(1) }
if three.map(\\.id) != ids { print("FAIL three-minute: " + three.map(\\.id).joined(separator: ",")); exit(1) }
if five.map(\\.id) != ids { print("FAIL five-minute: " + five.map(\\.id).joined(separator: ",")); exit(1) }
print("ok")
"""
        result = subprocess.run(["swift", "-"], input=code, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr[-1500:])
        self.assertEqual(result.stdout.strip(), "ok")


class DanaTests(unittest.TestCase):
    def setUp(self):
        self.lines = {r["id"]: r for r in json.loads((ELDER / "elder-script.json").read_text(encoding="utf-8"))}

    def test_dana_strings_in_seven_languages(self):
        for uid in ("ui.dana.title", "ui.dana.note", "ui.dana.share", "ui.dana.help",
                    "ui.dana.dhamma", "ui.dana.animal", "ui.dana.temple",
                    "ui.dana.record", "ui.dana.recorded", "ui.dana.linknote", "ui.dana.open"):
            self.assertIn(uid, self.lines)
            for lang in ALL:
                self.assertTrue(self.lines[uid][lang].strip(), (uid, lang))

    def test_dana_is_recorded_on_device_and_never_synced(self):
        day = (V13 / "MainTabsView.swift").read_text(encoding="utf-8")
        self.assertIn("var dana: [String]?", day)
        self.assertIn("var synced: PracticeLog.Day", day)
        sync = (V13 / "PracticeSync.swift").read_text(encoding="utf-8")
        self.assertNotIn("dana", sync)
        self.assertIn("guard before.synced != after.synced else { return }", sync)
        self.assertIn("let before = before.synced, after = after.synced", sync)
        self.assertIn("value.synced != PracticeLog.Day()", sync)
        chat = (V13 / "ChatClient.swift").read_text(encoding="utf-8")
        self.assertFalse("ManagerPracticeSync" in chat)
        self.assertFalse("manager/practice" in chat)
        self.assertIn('send("POST", "events",', sync)
        record = (ELDER / "ElderRecord.swift").read_text(encoding="utf-8")
        self.assertIn("func recordDana(", record)

    @unittest.skipUnless(shutil.which("swift"), "needs Swift")
    def test_dana_only_changes_do_not_trigger_sync_and_preserve_day_cleared(self):
        tabs = (V13 / "MainTabsView.swift").read_text(encoding="utf-8")
        start = tabs.index("    struct Day: Codable, Equatable {")
        end = tabs.index("\n    }\n", start) + 7
        day_struct = tabs[start:end]
        sync = (V13 / "PracticeSync.swift").read_text(encoding="utf-8")
        event = sync[sync.index("    struct Event:"):sync.index("    private struct State:")]
        events = sync[sync.index("    private func events("):sync.index("    private func migrate(")]
        code = """
import Foundation
struct PracticeLog {
""" + day_struct + """
}
enum AppConfig { static let appVersion = "test", appBuild = "test" }
enum PracticeView { static let dayFormat = DateFormatter() }
struct PracticeSync {
    static let distribution = "simulator"
""" + event + events + """
    func changes(_ from: PracticeLog.Day, _ to: PracticeLog.Day, historical: Bool = false) -> [Event] {
        events(before: from, after: to, day: "2020-01-01", backfill: historical, training: false)
    }
}
let sync = PracticeSync()
let empty = PracticeLog.Day()
var onlyDana = PracticeLog.Day()
onlyDana.dana = ["share"]
precondition(onlyDana != empty, "local UI reload must see dana change")
precondition(onlyDana.synced == empty, "dana-only write must not trigger sync")
var medAndDana = PracticeLog.Day()
medAndDana.minutes = 5
medAndDana.dana = ["share"]
var clearedMed = medAndDana
clearedMed.minutes = nil
precondition(clearedMed != empty, "dana remains stored locally")
precondition(clearedMed.synced == empty, "clearing synced fields must still match Day() for day_cleared")
precondition(sync.changes(empty, onlyDana, historical: true).isEmpty)
precondition(sync.changes(onlyDana, empty).isEmpty)
let cleared = sync.changes(medAndDana, clearedMed)
precondition(cleared.map { $0.type } == ["day_cleared"])
let recorded = sync.changes(empty, medAndDana)
precondition(recorded.map { $0.type } == ["meditation"])
precondition(recorded[0].day_duration_s == 300)
precondition(!recorded[0].json().keys.contains("dana"))
print("ok")
"""
        result = subprocess.run(["swift", "-"], input=code, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr[-1500:])
        self.assertEqual(result.stdout.strip(), "ok")

    def test_dana_never_reaches_payment_and_only_links_out(self):
        view = (ELDER / "ElderDana.swift").read_text(encoding="utf-8")
        for forbidden in ("StoreKit", "Product.", "purchase(", "SKPayment", "openURL", "V13Analytics"):
            self.assertNotIn(forbidden, view, forbidden)
        for url in ("j-theravada.com/support/dana-online", "abhayagiri.org/support/donations",
                    "doubutukikin.or.jp", "worldanimalprotection.org/donate"):
            self.assertIn(url, view)
        self.assertIn("Link(destination:", view)
        self.assertIn("not affiliated", self.lines["ui.dana.linknote"]["en"].lower())
        # The menu row exists, and the screen is reachable without blocking the practice.
        menu = (V13 / "MenuSheet.swift").read_text(encoding="utf-8")
        self.assertIn('destination(ElderScript.ui("dana.title"), "dana") { onWork("dana") }', menu)
        room = (ELDER / "ElderRoomView.swift").read_text(encoding="utf-8")
        self.assertIn('guard kind != "dana" else { act = .dana; return }', room)
        self.assertIn("case .dana:", room)


if __name__ == "__main__":
    unittest.main()
